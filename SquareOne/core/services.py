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
    def create_transaction(debit_user: User, credit_user: User, amount: float, transaction_type: str = 'EXPENSE'):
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
            # Default due date: 30 days from now
            from .models import Promise # Loop avoidance
            import datetime
            Promise.objects.create(
                borrower=debit_user,
                lender=credit_user,
                amount=amount,
                status=Promise.State.DUE,
                original_due_date=timezone.now() + datetime.timedelta(days=30)
            )
            
        elif transaction_type == 'PAYMENT':
            # Resolve existing promises?
            # For this MVP, we won't auto-resolve promises because a payment might cover multiple or partial promises.
            # But we could 'Settle' the oldest ones.
            # Leaving as Future Work or "Manual Settlement" in Admin for now to keep complexity down.
            pass

class GraphService:
    """
    Implements Graph Simplification (Min-Cash-Flow).
    Algorithm: Greedy Approach with Heaps.
    Complexity: O(N * M) or better using Heaps O(N log N).
    """
    
    @staticmethod
    def simplify_debts(balances: Dict[int, float]) -> List[Tuple[int, int, float]]:
        """
        Simplifies debts to minimize transaction count.
        Input: Dict mapping user_id -> net_balance (+ve = credit, -ve = debit)
        Output: List of tuples (debtor_id, creditor_id, amount)
        """
        debtors = [] # Max-heap for debtors (magnitude)
        creditors = [] # Max-heap for creditors (magnitude)
        
        for user_id, amount in balances.items():
            if amount < -0.01:
                # Debtor: owes money. Magnitude is -amount.
                # We want max magnitude. Heapq is min-heap.
                # Push -magnitude = -(-amount) = amount.
                # Example: balance -100. Mag 100. Push -100.
                # Wait, balance is -100. Magnitude is 100.
                # If we push balance directly (-100), then -100 < -50.
                # So we pop -100 (Balance -100) first.
                # So yes, push (amount, user_id) works directly for Debtors if we want largest debt first?
                # -100 is smaller than -50. Yes.
                heapq.heappush(debtors, (amount, user_id))
            elif amount > 0.01:
                # Creditor: owed money. Magnitude is amount.
                # We want max magnitude. Heapq is min-heap.
                # Push -amount. (e.g. 100 -> -100).
                # -100 < -50. So we pop -100.
                heapq.heappush(creditors, (-amount, user_id))
        
        transactions = []
        
        while debtors and creditors:
            # Debtor pop: -100 (Max debt magnitude)
            debt_val, debtor_id = heapq.heappop(debtors)
            debt_mag = -debt_val # 100
            
            # Creditor pop: -100 (Max credit magnitude)
            cred_val, creditor_id = heapq.heappop(creditors)
            cred_mag = -cred_val # 100
            
            # Minimal amount to settle
            amount = min(debt_mag, cred_mag)
            
            # Record transaction
            transactions.append((debtor_id, creditor_id, amount))
            
            # Update remaining
            rem_debt = debt_mag - amount
            rem_cred = cred_mag - amount
            
            # Push back if non-zero
            if rem_debt > 0.01:
                # Push back as negative balance: -rem_debt
                heapq.heappush(debtors, (-rem_debt, debtor_id))
            
            if rem_cred > 0.01:
                # Push back as negative magnitude: -rem_cred
                heapq.heappush(creditors, (-rem_cred, creditor_id))
                
        return transactions
