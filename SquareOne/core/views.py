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
        date_str = request.POST.get('due_date') # Format: YYYY-MM-DD from HTML date input
        
        # Simple validation
        if amount <= 0:
            return HttpResponseBadRequest("Amount must be positive")
            
        credit_user = User.objects.get(username=credit_username)
        
        due_date = None
        if date_str:
            from django.utils.dateparse import parse_date
            import datetime
            from django.utils import timezone
            parsed_date = parse_date(date_str)
            if parsed_date:
                # Convert date to datetime (end of day or current time? Usually EOD for deadlines, but let's keep it simple: Start of day in current time, or just naive conversion + make aware)
                # Actually, models.DateTimeField expects a datetime.
                # Let's clean this up:
                due_date = timezone.make_aware(datetime.datetime.combine(parsed_date, datetime.time.max))

        # Use TransactionService
        TransactionService.create_transaction(
            debit_user=credit_user, # The selected user (e.g. Alice) owes me (splits). Or I paid for them.
            credit_user=request.user, # I paid.
            amount=amount,
            transaction_type='EXPENSE',
            due_date=due_date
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
    HTMX: Debtor requests extension with Reason and Date.
    """
    promise = get_object_or_404(Promise, pk=promise_id, borrower=request.user)
    if promise.status == Promise.State.DUE:
        date_str = request.POST.get('requested_date')
        reason = request.POST.get('reason')
        
        if date_str:
            from django.utils.dateparse import parse_date
            import datetime
            from django.utils import timezone
            parsed_date = parse_date(date_str)
            if parsed_date:
                 requested_date = timezone.make_aware(datetime.datetime.combine(parsed_date, datetime.time.max))
                 promise.requested_due_date = requested_date
        
        if reason:
            promise.extension_reason = reason
            
        promise.status = Promise.State.EXTENSION_REQUESTED
        promise.save()
        return HttpResponse('<span class="text-yellow-500 fa-fade">Extension Requested</span>')
    return HttpResponseBadRequest("Invalid state")

@login_required
@require_POST
def accept_extension(request, promise_id):
    """
    HTMX: Lender accepts extension (possibly with modified date).
    """
    from .services import ExtensionService
    promise = get_object_or_404(Promise, pk=promise_id, lender=request.user)
    
    if promise.status == Promise.State.EXTENSION_REQUESTED:
        date_str = request.POST.get('new_due_date')
        if not date_str:
             return HttpResponseBadRequest("New Due Date Required")
             
        from django.utils.dateparse import parse_date
        import datetime
        from django.utils import timezone
        parsed_date = parse_date(date_str)
        if not parsed_date:
             return HttpResponseBadRequest("Invalid Date")
             
        new_due_date = timezone.make_aware(datetime.datetime.combine(parsed_date, datetime.time.max))
        
        # Service Call
        ExtensionService.process_acceptance(promise, new_due_date)
        
        return HttpResponse('<span class="text-green-500 font-bold">Agreed (Frozen)</span>')
    return HttpResponseBadRequest("Invalid state")

@login_required
@require_POST
def reject_extension(request, promise_id):
    """
    HTMX: Lender rejects extension.
    """
    from .services import ExtensionService
    promise = get_object_or_404(Promise, pk=promise_id, lender=request.user)
    
    if promise.status == Promise.State.EXTENSION_REQUESTED:
        ExtensionService.process_rejection(promise)
        return HttpResponse('<span class="text-red-500 font-bold">Rejected</span>')
    return HttpResponseBadRequest("Invalid state")
