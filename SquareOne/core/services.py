from django.db import transaction
from django.utils import timezone
from .models import LedgerEntry, Profile, Relationship
from django.contrib.auth.models import User
from typing import List, Dict, Tuple, Any
import math
import heapq
import datetime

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

class SplitStrategy:
    """
    Strategy Pattern for calculating expense splits.
    """
    @staticmethod
    def calculate_splits(split_type: str, total_amount: float, member_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Calculates how much each member owes.
        member_data: List of dicts [{'user': User, 'value': float (optional)}]
        Returns: List of dicts [{'user': User, 'amount': float}]
        """
        splits = []
        count = len(member_data)
        if count == 0:
            return []

        if split_type == 'EQUAL':
            # Split equally
            share = round(total_amount / count, 2)
            # Handle rounding difference on the first person (or last)
            # Simplification: Just give everyone share, ignore fractions of cents for MVP?
            # Better: Sum shares, add diff to first.
            total_allocated = share * count
            diff = total_amount - total_allocated
            
            for i, m in enumerate(member_data):
                amt = share
                if i == 0:
                    amt += diff
                splits.append({'user': m['user'], 'amount': amt})

        elif split_type == 'EXACT':
            # Value is exact amount
            total_claimed = sum(m.get('value', 0) for m in member_data)
            if abs(total_claimed - total_amount) > 0.05:
                raise ValueError(f"Amounts do not sum to total. Sum: {total_claimed}, Total: {total_amount}")
            
            for m in member_data:
                splits.append({'user': m['user'], 'amount': m.get('value', 0)})

        elif split_type == 'PERCENT':
            # Value is percentage (0-100)
            total_percent = sum(m.get('value', 0) for m in member_data)
            if abs(total_percent - 100) > 0.1:
                raise ValueError(f"Percentages do not sum to 100. Sum: {total_percent}")
            
            check_sum = 0.0
            for i, m in enumerate(member_data):
                # Calculate share
                share = round(total_amount * (m.get('value', 0) / 100.0), 2)
                if i == count - 1:
                    # Adjust last to match total exactly
                    share = total_amount - check_sum
                else:
                    check_sum += share
                
                splits.append({'user': m['user'], 'amount': share})
        
        return splits


class GraphService:
    """
    Handles Graph Algorithms for Debt Simplification.
    """
    @staticmethod
    def simplify_debts(balances: Dict[int, float]) -> List[Tuple[int, int, float]]:
        """
        Min-Cash-Flow Algorithm (Greedy Approach).
        Input: Dict {user_id: net_balance}
        Output: List of Transactions [(debtor_id, creditor_id, amount)]
        Complexity: O(N log N) due to sorting/heap.
        """
        # Separate into Debtors and Creditors
        debtors = []
        creditors = []
        
        for uid, amount in balances.items():
            if amount < -0.01:
                # Debtors have negative balance
                heapq.heappush(debtors, (amount, uid)) # Min-heap naturally sorts negative
            elif amount > 0.01:
                # Creditors have positive balance
                # Python's heapq is min-heap. We want max creditor.
                # Store as negative to pop 'smallest' (most negative) which corresponds to largest magnitude
                heapq.heappush(creditors, (-amount, uid))
                
        transactions = []
        
        while debtors and creditors:
            debt_val, debtor = heapq.heappop(debtors) # e.g. -100
            credit_val, creditor = heapq.heappop(creditors) # e.g. -50 (represents +50)
            
            # Amount to settle is min(abs(debt), abs(credit))
            amount = min(-debt_val, -credit_val)
            
            # Record transaction
            transactions.append((debtor, creditor, round(amount, 2)))
            
            # Update remaining
            remaining_debt = debt_val + amount # -100 + 50 = -50
            remaining_credit = credit_val + amount # -50 + 50 = 0
            
            if remaining_debt < -0.01:
                heapq.heappush(debtors, (remaining_debt, debtor))
                
            if remaining_credit < -0.01:
                heapq.heappush(creditors, (remaining_credit, creditor))
                
        return transactions

    @staticmethod
    @transaction.atomic
    def simplify_group_debts(group):
        """
        Applies simplification to a specific group.
        1. Accesses all *Active* Promises in the group.
        2. Calculates Net Balances.
        3. Computes Simplified Edges.
        4. Replaces old Promises with new Simplified Promises.
        """
        # Note: This implementation assumes we have a way to filter promises by group.
        # Required Model Change or Logic: Promises don't strictly have a 'group' FK in the provided model snippet.
        # But Expenses do. And Promises are created from Expenses.
        # Logic: Filter Promises linked to Expenses in this group.
        from .models import Promise, Expense
        
        # 1. Fetch relevant active promises
        # Promises where the associated expense belongs to this group
        # Since Promise doesn't direct link to Expense in the model shown (it links User-User), 
        # we might need to rely on the general "Group Balance" concept.
        # "Group Simplification" usually implies simplifying *all* debts between members of the group, 
        # regardless of specific expense origin, assuming they only transact within this group context 
        # or we treat the group as a closed system.
        
        # For this audit, we'll try to be safe. If we simplify *all* debts between these users, 
        # it might affect non-group debts if they exist. 
        # However, typically 'simplify_debts(group)' implies we look at the group's net balances.
        
        # Calculate balances for group members
        # We need a selector for this. Let's do it ad-hoc here for the service.
        members = group.members.all()
        member_ids = set(m.id for m in members)
        
        balances = {uid: 0.0 for uid in member_ids}
        
        # Get all active promises between these members
        relevant_promises = Promise.objects.filter(
            borrower__in=members,
            lender__in=members,
            status__in=[Promise.State.DUE, Promise.State.EXTENSION_REQUESTED]
        )
        
        if not relevant_promises.exists():
            return
            
        for p in relevant_promises:
            balances[p.borrower.id] -= float(p.amount)
            balances[p.lender.id] += float(p.amount)
            
        # 2. Compute Simplification
        simplified_txs = GraphService.simplify_debts(balances)
        
        # 3. Apply Changes
        # Strategy: Mark all old relevant promises as 'SETTLED' (or specific 'SIMPLIFIED' status)
        # And create new ones.
        
        # We'll treat them as SETTLED for now to clean slate.
        relevant_promises.update(status=Promise.State.SETTLED, settled_at=timezone.now())
        
        # Create new Promises
        count = 0
        for debtor_id, creditor_id, amount in simplified_txs:
            if amount <= 0.01:
                continue
                
            Promise.objects.create(
                borrower_id=debtor_id,
                lender_id=creditor_id,
                amount=amount,
                status=Promise.State.DUE,
                original_due_date=timezone.now() + datetime.timedelta(days=30) 
            )
            count += 1
            
        return count


class TransactionService:
    """
    Handles creation of complex objects (Expenses + Splits + Ledger Entries).
    Uses Atomic Transactions.
    """
    
    @staticmethod
    @transaction.atomic
    def create_expense(payer: User, amount: float, description: str, split_type: str, member_data: List[Dict[str, Any]], group=None):
        """
        Creates an Expense and corresponding LedgerEntries (and Promises).
        """
        # 1. Create Expense Record
        from .models import Expense, Promise # Avoid circular import
        
        expense = Expense.objects.create(
            payer=payer,
            group=group,
            amount=amount,
            description=description,
            split_type=split_type
        )
        
        # 2. Calculate Splits
        splits = SplitStrategy.calculate_splits(split_type, amount, member_data)
        
        
        # 3. Create Ledger Entries & Promises for each split
        for split in splits:
            debtor = split['user']
            debt_amount = split['amount']
            
            if debtor == payer:
                continue # Skip self-debt
                
            if debt_amount <= 0:
                continue

            # Create Ledger Entry
            LedgerEntry.objects.create(
                expense=expense,
                debit_user=debtor,
                credit_user=payer,
                amount=debt_amount,
                transaction_type='EXPENSE'
            )
            
            # Create Promise
            Promise.objects.create(
                borrower=debtor,
                lender=payer,
                amount=debt_amount,
                status=Promise.State.DUE,
                original_due_date=timezone.now() + datetime.timedelta(days=30)
            )

            # Ensure Relationship Exists
            # Payer -> Debtor
            from .models import Relationship
            Relationship.objects.get_or_create(user_a=min(payer, debtor, key=lambda x: x.id),
                                            user_b=max(payer, debtor, key=lambda x: x.id))
        
        # 4. Trigger Simplification if Group Exists
        if group:
            GraphService.simplify_group_debts(group)
            
        return expense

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
        Updates scoring:
        - Borrower Reliability: Decreases (failure to meet original).
        - Lender Empathy: Increases (flexibility).
        - Synergy: Increases.
        """
        # 1. Update Promise
        promise.original_due_date = new_due_date
        # Reset to DUE so it continues being tracked as an active promise
        promise.status = 'DUE'
        promise.save()
        
        # 2. Score Updates
        borrower_profile = promise.borrower.profile
        lender_profile = promise.lender.profile
        
        # Borrower Penalty: Reliability hit for needing extension
        # Decrease by 10 points (floor at 0)
        borrower_profile.reliability_rating = max(0.0, borrower_profile.reliability_rating - 10.0)
        borrower_profile.save()
        
        # Lender Reward: Empathy boost for granting extension
        # Increase by 5 points (cap at 100)
        lender_profile.empathy_index = min(100.0, lender_profile.empathy_index + 5.0)
        lender_profile.save()
        
        # 3. Improve Synergy
        # Ensure consistent ordering
        u1, u2 = (promise.borrower, promise.lender) if promise.borrower.id < promise.lender.id else (promise.lender, promise.borrower)
        
        rel, created = Relationship.objects.get_or_create(
            user_a=u1,
            user_b=u2
        )
        
        # Boost Synergy: +2.0
        rel.synergy_score = min(100.0, rel.synergy_score + 2.0)
        rel.save()

