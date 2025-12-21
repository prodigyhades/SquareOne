"""
Business Logic & Mutations
Encapsulates complex write operations (creates, updates) to keep views clean and ensure data integrity.
"""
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
        if days_overdue <= 0:
            return 0.0
        return base_penalty * (days_overdue ** 1.5)


    @staticmethod
    def calculate_sybil_damper(amount: float, forgiveness_count: int) -> float:
        if amount <= 0:
            return 0.0

        
        base_impact = math.log10(float(amount)) * 10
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
        # Separate into Debtors and Creditors
        debtors = []
        creditors = []
        
        for uid, amount in balances.items():
            if amount < -0.01:
                heapq.heappush(debtors, (amount, uid)) 
            elif amount > 0.01:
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
        from .models import Promise, Expense
        
        members = group.members.all()
        # Simplification logic for group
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
            
        simplified_txs = GraphService.simplify_debts(balances)
        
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
        from .models import Expense, Promise 
        
        expense = Expense.objects.create(
            payer=payer,
            group=group,
            amount=amount,
            description=description,
            split_type=split_type
        )
        
        splits = SplitStrategy.calculate_splits(split_type, amount, member_data)
        
        for split in splits:
            debtor = split['user']
            debt_amount = split['amount']
            
            if debtor == payer:
                continue 
                
            if debt_amount <= 0:
                continue

            LedgerEntry.objects.create(
                expense=expense,
                debit_user=debtor,
                credit_user=payer,
                amount=debt_amount,
                transaction_type='EXPENSE'
            )
            
            Promise.objects.create(
                borrower=debtor,
                lender=payer,
                amount=debt_amount,
                status=Promise.State.DUE,
                original_due_date=timezone.now() + datetime.timedelta(days=30)
            )

            from .models import Relationship
            Relationship.objects.get_or_create(user_a=min(payer, debtor, key=lambda x: x.id),
                                            user_b=max(payer, debtor, key=lambda x: x.id))
        
        if group:
            GraphService.simplify_group_debts(group)
            
        return expense


    @staticmethod
    @transaction.atomic
    def process_forgiveness(debtor: Profile, creditor: Profile, amount: float):
        LedgerEntry.objects.create(
            debit_user=debtor.user,
            credit_user=creditor.user,
            amount=amount,
            transaction_type='FORGIVENESS'
        )
        
        u1, u2 = (debtor.user, creditor.user) if debtor.user.id < creditor.user.id else (creditor.user, debtor.user)
        
        rel, created = Relationship.objects.get_or_create(
            user_a=u1,
            user_b=u2
        )
        
        k = rel.forgiveness_count
        
        impact = ScoringService.calculate_sybil_damper(amount, k)
        
        new_synergy = min(100.0, rel.synergy_score + impact)
        rel.synergy_score = new_synergy
        rel.forgiveness_count += 1
        rel.save()
        
        creditor.empathy_index += impact * 0.1
        creditor.save()
        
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
        lender_profile = promise.lender.profile
        lender_profile.empathy_index = max(0.0, lender_profile.empathy_index - 0.5)
        lender_profile.save()
        
        promise.status = 'DUE'
        promise.save()

        
    @staticmethod
    @transaction.atomic
    def process_acceptance(promise: 'Promise', new_due_date):
        promise.original_due_date = new_due_date
        promise.status = 'DUE'
        promise.save()
        
        borrower_profile = promise.borrower.profile
        lender_profile = promise.lender.profile
        
        borrower_profile.reliability_rating = max(0.0, borrower_profile.reliability_rating - 10.0)
        borrower_profile.save()
        
        lender_profile.empathy_index = min(100.0, lender_profile.empathy_index + 5.0)
        lender_profile.save()
        
        u1, u2 = (promise.borrower, promise.lender) if promise.borrower.id < promise.lender.id else (promise.lender, promise.borrower)
        
        rel, created = Relationship.objects.get_or_create(
            user_a=u1,
            user_b=u2
        )
        
        rel.synergy_score = min(100.0, rel.synergy_score + 2.0)
        rel.save()


