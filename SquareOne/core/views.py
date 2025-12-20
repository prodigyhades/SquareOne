from django.shortcuts import render, get_object_or_404
from django.http import HttpResponse, HttpResponseBadRequest
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required
from .services import TransactionService
from .selectors import get_net_balances, get_profile
from django.contrib.auth.models import User

@login_required
def dashboard(request):
    """
    Main dashboard view.
    """
    user = request.user
    balances = get_net_balances(user)
    profile = get_profile(user)
    
    context = {
        'profile': profile,
        'balances': balances,
    }
    return render(request, 'core/dashboard.html', context)

@login_required
@require_POST
def add_transaction(request):
    """
    HTMX: Adds a transaction.
    Uses TransactionService.
    """
    try:
        credit_username = request.POST.get('credit_user')
        amount = float(request.POST.get('amount'))
        
        # Simple validation
        if amount <= 0:
            return HttpResponseBadRequest("Amount must be positive")
            
        credit_user = User.objects.get(username=credit_username)
        
        # Use TransactionService
        TransactionService.create_transaction(
            debit_user=credit_user, # The selected user (e.g. Alice) owes me (splits). Or I paid for them.
            credit_user=request.user, # I paid.
            amount=amount,
            transaction_type='EXPENSE'
        )
        
    except Exception as e:
        return HttpResponseBadRequest(str(e))
    
    return HttpResponse("Transaction Added")

@login_required
@require_POST
def settle_debt(request):
    """
    HTMX: Settles debt.
    """
    try:
        creditor_id = request.POST.get('creditor_id')
        # In this view, User (Debtor) is settling up with Creditor (creditor_id)
        
        # Get Current Balance
        balances = get_net_balances(request.user)
        
        amount_owed = -balances.get(int(creditor_id), 0)
        
        if amount_owed <= 0:
             return HttpResponseBadRequest("No debt to settle.")
             
        credit_user = User.objects.get(pk=creditor_id)
        
        TransactionService.create_transaction(
            debit_user=credit_user, # Alice (Receives)
            credit_user=request.user, # Me (Pays)
            amount=amount_owed,
            transaction_type='PAYMENT'
        )
        
        return HttpResponse("Debt Settled")

    except Exception as e:
        return HttpResponseBadRequest(str(e))
