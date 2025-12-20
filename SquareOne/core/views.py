from django.shortcuts import render, get_object_or_404
from django.http import HttpResponse, HttpResponseBadRequest
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required
from .services import TransactionService
from .selectors import get_net_balances, get_profile, get_active_promises
from django.contrib.auth.models import User
from .models import Promise

@login_required
def dashboard(request):
    """
    Main dashboard view.
    """
    user = request.user
    raw_balances = get_net_balances(user)
    
    # Enrich balances with User objects
    balance_user_ids = raw_balances.keys()
    balance_users = User.objects.filter(id__in=balance_user_ids)
    user_map = {u.id: u for u in balance_users}
    
    # Create dict: {User_obj: amount}
    balances = {user_map[uid]: amt for uid, amt in raw_balances.items() if uid in user_map}

    profile = get_profile(user)
    promises = get_active_promises(user)
    
    context = {
        'profile': profile,
        'balances': balances,
        'promises': promises,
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

@login_required
@require_POST
def request_extension(request, promise_id):
    """
    HTMX: Debtor requests extension.
    """
    promise = get_object_or_404(Promise, pk=promise_id, borrower=request.user)
    if promise.status == Promise.State.DUE:
        promise.status = Promise.State.EXTENSION_REQUESTED
        promise.save()
        return HttpResponse('<span class="text-yellow-500">Extension Requested</span>')
    return HttpResponseBadRequest("Invalid state")

@login_required
@require_POST
def agree_extension(request, promise_id):
    """
    HTMX: Lender agrees to extension.
    """
    promise = get_object_or_404(Promise, pk=promise_id, lender=request.user)
    if promise.status == Promise.State.EXTENSION_REQUESTED:
        promise.status = Promise.State.AGREED
        promise.save()
        return HttpResponse('<span class="text-green-500">Agreed (Frozen)</span>')
    return HttpResponseBadRequest("Invalid state")
