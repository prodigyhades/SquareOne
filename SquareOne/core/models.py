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

    debit_user = models.ForeignKey(User, related_name="debits", on_delete=models.PROTECT)
    credit_user = models.ForeignKey(User, related_name="credits", on_delete=models.PROTECT)
    amount = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0.01)])
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    timestamp = models.DateTimeField(default=timezone.now)
    
    # Immutable constraint handled in logic/permissions, but good to mark as such
    
    def __str__(self):
        return f"{self.debit_user} -> {self.credit_user}: {self.amount} ({self.transaction_type})"
    
    def save(self, *args, **kwargs):
        if self.pk:
            raise ValueError("LedgerEntry is immutable.")
        super().save(*args, **kwargs)
