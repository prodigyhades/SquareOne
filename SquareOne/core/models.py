from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
import math

class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    reliability_rating = models.FloatField(default=1000.0, help_text="The Borrower Score")
    empathy_index = models.FloatField(default=50.0, help_text="The Lender Score")
    sybil_flag = models.BooleanField(default=False, help_text="Auto-set if forgiveness_ratio > 0.5")

    def __str__(self):
        return f"{self.user.username} (R:{self.reliability_rating})"

    @property
    def vwat(self):
        """
        Volume-Weighted Average Settlement Time (VWAT) - User Definition
        Formula: Average( (Settled_Date - Due_Date) / Amount )
        Interpretation: Days late per unit of currency.
        """
        settled_promises = self.user.promises_made.filter(status='SETTLED', settled_at__isnull=False)
        
        count = settled_promises.count()
        if count == 0:
            return 0.0
        
        total_score = 0.0
        
        for p in settled_promises:
            # Days Difference: (Settled At - Original Due Date)
            # Positive = Late, Negative = Early
            delta = p.settled_at - p.original_due_date
            days_diff = delta.total_seconds() / 86400.0
            
            amount = float(p.amount)
            if amount > 0:
                total_score += (days_diff / amount)
            
        return total_score / count

class Group(models.Model):
    name = models.CharField(max_length=100)
    members = models.ManyToManyField(User, related_name="expense_groups")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

class Expense(models.Model):
    SPLIT_TYPES = [
        ('EQUAL', 'Equal Split'),
        ('EXACT', 'Exact Amount'),
        ('PERCENT', 'Percentage Split'),
    ]
    
    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name="expenses", null=True, blank=True)
    payer = models.ForeignKey(User, on_delete=models.PROTECT, related_name="expenses_paid")
    amount = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0.01)])
    description = models.CharField(max_length=200)
    split_type = models.CharField(max_length=20, choices=SPLIT_TYPES, default='EQUAL')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.description} ({self.amount})"

class Relationship(models.Model):
    user_a = models.ForeignKey(User, related_name="relationships_as_a", on_delete=models.CASCADE)
    user_b = models.ForeignKey(User, related_name="relationships_as_b", on_delete=models.CASCADE)
    synergy_score = models.FloatField(default=0.0, validators=[MinValueValidator(0), MaxValueValidator(100)])
    forgiveness_count = models.IntegerField(default=0, help_text="Used for Sybil Damper formula")

    class Meta:
        unique_together = ('user_a', 'user_b')

    def __str__(self):
        return f"{self.user_a} <-> {self.user_b}"

class LedgerEntry(models.Model):
    TRANSACTION_TYPES = [
        ('EXPENSE', 'Expense'),
        ('PAYMENT', 'Payment'),
        ('FORGIVENESS', 'Forgiveness'),
    ]

    expense = models.ForeignKey(Expense, on_delete=models.CASCADE, related_name="ledger_entries", null=True, blank=True)
    debit_user = models.ForeignKey(User, related_name="debits", on_delete=models.PROTECT)
    credit_user = models.ForeignKey(User, related_name="credits", on_delete=models.PROTECT)
    amount = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0.01)])
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    timestamp = models.DateTimeField(default=timezone.now)
    
    # Immutable constraint handled in logic/permissions, but good to mark as such
    
    def __str__(self):
        return f"{self.debit_user} -> {self.credit_user}: {self.amount} ({self.transaction_type})"
    
        if self.pk:
            raise ValueError("LedgerEntry is immutable.")
        super().save(*args, **kwargs)


class Promise(models.Model):
    """
    The Promise Protocol (State Machine)
    Tracks the lifecycle of a debt agreement.
    """
    class State(models.TextChoices):
        DUE = 'DUE', 'Due'
        EXTENSION_REQUESTED = 'EXTENSION_REQUESTED', 'Extension Requested'
        AGREED = 'AGREED', 'Agreed' # Freezes decay
        SETTLED = 'SETTLED', 'Settled'

    borrower = models.ForeignKey(User, related_name="promises_made", on_delete=models.PROTECT)
    lender = models.ForeignKey(User, related_name="promises_received", on_delete=models.PROTECT)
    amount = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0.01)])
    status = models.CharField(max_length=20, choices=State.choices, default=State.DUE)
    
    original_due_date = models.DateTimeField()
    frozen_at = models.DateTimeField(null=True, blank=True, help_text="Timestamp when state moved to AGREED")
    
    # Extension Negotiation Fields
    requested_due_date = models.DateTimeField(null=True, blank=True)
    extension_reason = models.TextField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.borrower} promised {self.lender} {self.amount} ({self.status})"

    settled_at = models.DateTimeField(null=True, blank=True, help_text="Timestamp when state moved to SETTLED")

    def save(self, *args, **kwargs):
        # Logic: Transitioning to AGREED freezes the "Days Overdue" counter
        if self.status == self.State.AGREED and not self.frozen_at:
            self.frozen_at = timezone.now()
        super().save(*args, **kwargs)

    @property
    def days_overdue(self):
        """
        Calculates days overdue based on state.
        If AGREED, time stops at frozen_at.
        """
        end_time = self.frozen_at if (self.status == self.State.AGREED and self.frozen_at) else timezone.now()
        if end_time > self.original_due_date:
             delta = end_time - self.original_due_date
             return max(0.0, delta.days + (delta.seconds / 86400))
        return 0.0
