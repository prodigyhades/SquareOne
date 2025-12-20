from django.db import transaction
from django.utils import timezone
from .models import LedgerEntry, Profile, Relationship
from django.contrib.auth.models import User
from typing import List, Dict, Tuple
import math
import heapq

# Business Logic Layer

class ScoringService:
    """
    Handles calculation of Reliability and Empathy scores.
    """
    
    @staticmethod
    def calculate_decay_penalty(base_penalty: float, days_overdue: float) -> float:
        """
        Credibility Decay (Time Value of Money Model)
        Formula: P(t) = P_base * (1 + r)^t
        Implementation: penalty = base_penalty * (days_overdue ** 1.5)
        
        Reasoning: The longer a debt is unpaid, the "cost" accelerates non-linearly.
        """
        # Using the specific implementation formula requested:
        # penalty = base_penalty * (days_overdue ** 1.5)
        if days_overdue <= 0:
            return 0.0
        return base_penalty * (days_overdue ** 1.5)

    @staticmethod
    def calculate_sybil_damper(amount: float, forgiveness_count: int) -> float:
        """
        The Sybil Damper (Diminishing Returns Model)
        Formula: E = (log10(Amount) * 10) * (0.5 ^ k)
        Where k = count of previous forgiveness events.
        
        Reasoning:
        - Logarithmic Scaling: Prevents Whales from dominating.
        - Exponential Decay: Prevents loop farming.
        """
        if amount <= 0:
            return 0.0
        
        # log10(Amount) * 10
        base_impact = math.log10(float(amount)) * 10
        
        # Damping factor: 0.5 ^ k
        damping_factor = 0.5 ** forgiveness_count
        
        return base_impact * damping_factor

class TransactionService:
    """
    Handles creation of complex objects (Expenses + Splits + Ledger Entries).
    Uses Atomic Transactions.
    """
    
    @staticmethod
    @transaction.atomic
    def process_forgiveness(debtor: Profile, creditor: Profile, amount: float):
        """
        Processes a forgiveness transaction and updates scores using Sybil Damper.
        """
        # 1. Create Ledger Entry
        LedgerEntry.objects.create(
            debit_user=debtor.user,
            credit_user=creditor.user,
            amount=amount,
            transaction_type='FORGIVENESS'
        )
        
        # 2. Update Relationship (Synergy & Forgiveness Count)
        # Ensure consistent ordering for unique_together constraint lookup
        u1, u2 = (debtor.user, creditor.user) if debtor.user.id < creditor.user.id else (creditor.user, debtor.user)
        
        rel, created = Relationship.objects.get_or_create(
            user_a=u1,
            user_b=u2
        )
        
        # Current forgiveness count for this specific pair
        # Note: The Requirement says "count of previous forgiveness events with this specific user".
        # Assuming directionality matters, but Relationship is undirected (A-B).
        # We will track count on the Relationship object.
        
        k = rel.forgiveness_count
        
        # 3. Calculate Impact
        impact = ScoringService.calculate_sybil_damper(amount, k)
        
        # 4. Apply Impact
        # Improve Synergy
        new_synergy = min(100.0, rel.synergy_score + impact)
        rel.synergy_score = new_synergy
        rel.forgiveness_count += 1
        rel.save()
        
        # Optionally update Empathy (Lender) and Reliability (Borrower)
        # (Not strictly specified in formulas, but implied by 'Dual-Reputation' Engine)
        creditor.empathy_index += impact * 0.1 # Small boost to empathy
        creditor.save()
        
        # Reliability recovery could be modeled here too
        return new_synergy

    @staticmethod
    @transaction.atomic
    def create_transaction(debit_user: User, credit_user: User, amount: float, transaction_type: str = 'EXPENSE', due_date=None):
        """
        Creates a simple transaction (Expense or Payment).
        Also manages Lifecycle of Promises.
        """
        LedgerEntry.objects.create(
            debit_user=debit_user,
            credit_user=credit_user,
            amount=amount,
            transaction_type=transaction_type
        )
        
        if transaction_type == 'EXPENSE':
            # Create a Promise to pay back
            # Default due date: 7 days from now (if not specified)
            from .models import Promise # Loop avoidance
            import datetime
            
            if not due_date:
                due_date = timezone.now() + datetime.timedelta(days=7)
                
            Promise.objects.create(
                borrower=debit_user,
                lender=credit_user,
                amount=amount,
                status=Promise.State.DUE,
                original_due_date=due_date
            )
            
        elif transaction_type == 'PAYMENT':
            # Resolve existing promises logic: "Burn Down" strategy
            # When A pays B, we look for A's promises to B and settle them oldest first.
            from .models import Promise
            
            # Fetch active promises from Debtor (Payer) to Creditor (Payee)
            # In a PAYMENT transaction:
            # debit_user = Payee (Recipient)
            # credit_user = Payer (Sender)
            # We want to settle promises where Payer owed Payee.
            active_promises = Promise.objects.filter(
                borrower=credit_user, # Payer
                lender=debit_user     # Payee
            ).exclude(status=Promise.State.SETTLED).order_by('created_at')
            
            remaining_payment = amount
            
            for promise in active_promises:
                if remaining_payment <= 0:
                    break
                    
                # Full settlement of this promise
                if remaining_payment >= promise.amount:
                    promise.status = Promise.State.SETTLED
                    promise.settled_at = timezone.now()
                    promise.save()
                    remaining_payment -= float(promise.amount)
                else:
                    # For MVP, we won't partial settle.
                    pass

class ExtensionService:
    """
    Handles the negotiation logic for Promise Extensions.
    """
    
    @staticmethod
    @transaction.atomic
    def process_rejection(promise: 'Promise'):
        """
        Lender rejects the extension.
        Penalty: Decreases Lender's Empathy Score.
        """
        lender_profile = promise.lender.profile
        
        # Penality: -0.5 Empathy (Hardcoded for now)
        lender_profile.empathy_index = max(0.0, lender_profile.empathy_index - 0.5)
        lender_profile.save()
        
        # Reset Promise State
        promise.status = 'DUE' # Use string or import Promise.State
        promise.save()
        
    @staticmethod
    @transaction.atomic
    def process_acceptance(promise: 'Promise', new_due_date):
        """
        Lender accepts the extension (possibly with a modified date).
        Reward: Increases Relationship Synergy.
        """
        # Update Promise
        promise.original_due_date = new_due_date
        promise.status = 'AGREED'
        promise.save()
        
        # Improve Synergy
        # Ensure consistent ordering
        u1, u2 = (promise.borrower, promise.lender) if promise.borrower.id < promise.lender.id else (promise.lender, promise.borrower)
        
        rel, created = Relationship.objects.get_or_create(
            user_a=u1,
            user_b=u2
        )
        
        # Boost Synergy: +2.0
        rel.synergy_score = min(100.0, rel.synergy_score + 2.0)
        rel.save()

