"""
Data Export Service (Analytics Integration Socket)

This module acts as a 'Data Mart' aggregation layer for Data Analysts.
It provides flattened, analysis-ready views of User Risk Profiles, abstracting
away the complex relational JOINs of the transactional ledger.
"""

from django.db.models import Sum, Count, F, Q
from django.contrib.auth.models import User
from core.models import Promise, Relationship, LedgerEntry
from django.utils import timezone

def get_user_risk_profile_flat(user_id: int) -> dict:
    """
    Aggregates a user's risk metrics into a flat dictionary (JSON-ready).
    Consumed by: Data Science Team (Risk Modeling Pipeline)
    """
    try:
        user = User.objects.get(pk=user_id)
        profile = user.profile
        
        # 1. Avg Settlement Time calculation
        settled_promises = Promise.objects.filter(
            borrower=user, 
            status=Promise.State.SETTLED,
            settled_at__isnull=False
        )
        
        avg_settlement_days = 0.0
        if settled_promises.exists():
            total_days = 0.0
            for p in settled_promises:
                delta = p.settled_at - p.original_due_date
                total_days += max(0, delta.days)
            avg_settlement_days = total_days / settled_promises.count()
            
        # 2. Synergy Network Density (Connections with > 50 Score)
        # Note: Relations are stored uniquely as user_a <-> user_b
        synergy_density = Relationship.objects.filter(
            Q(user_a=user) | Q(user_b=user),
            synergy_score__gt=50
        ).count()
        
        # 3. Broken Promises Ratio (Approximated by Overdue / Total Active+Settled)
        total_promises = Promise.objects.filter(borrower=user).count()
        overdue_promises = 0
        if total_promises > 0:
            # Re-calculating concise overdue check for reporting
            # In a real warehouse, this would be a historical snapshot count
            active = Promise.objects.filter(borrower=user).exclude(status='SETTLED')
            now = timezone.now()
            for p in active:
                if p.original_due_date < now:
                    overdue_promises += 1
            
        broken_ratio = (overdue_promises / total_promises) if total_promises > 0 else 0.0
        
        return {
            "user_id": user.id,
            "username": user.username,
            "current_reliability": profile.reliability_rating,
            "avg_settlement_time_days": round(avg_settlement_days, 2),
            "total_interest_saved": 0.0, # Placeholder
            "synergy_network_density": synergy_density,
            "broken_promises_ratio": round(broken_ratio, 2),
            "generated_at": timezone.now().isoformat()
        }
        
    except User.DoesNotExist:
        return {"error": "User not found"}
