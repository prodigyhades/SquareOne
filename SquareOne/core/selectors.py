from .models import Profile, Relationship, LedgerEntry
from django.db.models import Sum, Q
from django.contrib.auth.models import User
from typing import List, Dict, Any

# Data Access Layer (Readers)
# Pattern: Information Expert

def get_profile(user: User) -> Profile:
    return Profile.objects.get(user=user)

def get_user_reliability(user: User) -> float:
    return getattr(user.profile, 'reliability_rating', 0.0)

def get_relationships_for_user(user: User) -> List[Dict[str, Any]]:
    """
    Returns specific relationship details for a user.
    """
    rels = Relationship.objects.filter(Q(user_a=user) | Q(user_b=user))
    return rels

def get_net_balances(user: User) -> Dict[str, float]:
    """
    Calculates net balances (Credits - Debits) for a user against all others.
    """
    credits = LedgerEntry.objects.filter(credit_user=user).values('debit_user').annotate(total=Sum('amount'))
    debits = LedgerEntry.objects.filter(debit_user=user).values('credit_user').annotate(total=Sum('amount'))
    
    balances = {}
    
    for c in credits:
        other = c['debit_user']
        balances[other] = balances.get(other, 0) + float(c['total'])
        
    for d in debits:
        other = d['credit_user']
        balances[other] = balances.get(other, 0) - float(d['total'])
        
    return balances

def get_top_lenders_by_empathy(limit: int = 3):
    return Profile.objects.order_by('-empathy_index')[:limit]

def get_active_promises(user: User) -> Dict[str, Any]:
    from .models import Promise
    return {
        'made': Promise.objects.filter(borrower=user).exclude(status=Promise.State.SETTLED).order_by('original_due_date'),
        'received': Promise.objects.filter(lender=user).exclude(status=Promise.State.SETTLED).order_by('original_due_date')
    }

def get_heatmap_data(user: User) -> List[Dict[str, Any]]:
    """
    Generates data for the Repayment Heatmap.
    """
    import calendar
    from django.utils import timezone
    from datetime import date
    from django.db.models import Count
    
    today = timezone.now().date()
    year = today.year
    month = today.month
    
    num_days = calendar.monthrange(year, month)[1]
    
    payments = LedgerEntry.objects.filter(
        credit_user=user,
        transaction_type='PAYMENT',
        timestamp__year=year,
        timestamp__month=month
    ).values('timestamp__date').annotate(
        count=Count('id')
    )
    
    payment_map = {p['timestamp__date']: p for p in payments}
    
    heatmap = []
    for day in range(1, num_days + 1):
        current_date = date(year, month, day)
        data = payment_map.get(current_date, {'count': 0})
        count = data['count']
        
        # Intensity 0-4
        if count == 0: intensity = 0
        elif count == 1: intensity = 1
        elif count == 2: intensity = 2
        elif count <= 4: intensity = 3
        else: intensity = 4
            
        heatmap.append({
            'date': current_date,
            'count': count,
            'intensity': intensity,
            'is_today': (current_date == today)
        })
        
    return heatmap

def get_recent_transactions(user: User, limit: int = 50) -> List[LedgerEntry]:
    """
    Returns the latest transactions for the user (Audit Log).
    """
    return LedgerEntry.objects.filter(
        Q(debit_user=user) | Q(credit_user=user)
    ).order_by('-timestamp')[:limit]

def get_user_network_stats(user: User) -> List[Dict[str, Any]]:
    """
    Returns network stats for the user (Synergy, Balances).
    Sorted by Synergy Score (Desc).
    """
    # 1. Get Balances
    balances = get_net_balances(user) # Returns {user_id: amount}
    
    # 2. Get Relationships
    rels = Relationship.objects.filter(Q(user_a=user) | Q(user_b=user))
    rel_map = {}
    for r in rels:
        other = r.user_b if r.user_a == user else r.user_a
        # Use ID for mapping since generic user object might not hash same
        rel_map[other.id] = r
        
    # 3. Merge
    all_user_ids = set(balances.keys()) | set(rel_map.keys())
    
    if not all_user_ids:
        return []
        
    users = User.objects.filter(id__in=all_user_ids)
    
    stats = []
    for u in users:
        net = balances.get(u.id, 0.0)
        rel = rel_map.get(u.id)
        # Default to 50.0 (Neutral) if no relationship object exists
        synergy = rel.synergy_score if rel else 50.0
        
        status = "Neutral"
        if synergy >= 80: status = "Trustworthy"
        elif synergy < 40: status = "Risk"
        # else range 40-79 is Neutral (default)
        
        stats.append({
            'user': u,
            'net_balance': net,
            'synergy_score': synergy,
            'synergy_percent': f"{synergy}%",
            'status': status
        })
        
    # Sort by Synergy Descending
    stats.sort(key=lambda x: x['synergy_score'], reverse=True)
    return stats
