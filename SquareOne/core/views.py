from django.shortcuts import render, get_object_or_404
from django.http import HttpResponse, HttpResponseBadRequest
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required
from .services import TransactionService
from .selectors import get_net_balances, get_profile, get_active_promises
from django.contrib.auth.models import User
from .models import Promise, Group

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
    Handles P2P (Legacy) and Group Expenses (Phase 6).
    """
    try:
        # Common fields
        amount = float(request.POST.get('amount'))
        description = request.POST.get('description', 'Expense')
        
        if amount <= 0:
            return HttpResponseBadRequest("Amount must be positive")

        # Check if Group Expense
        group_id = request.POST.get('group_id')
        
        if group_id:
            # Group Expense Logic
            group = get_object_or_404(Group, pk=group_id)
            payer_username = request.POST.get('payer')
            payer = User.objects.get(username=payer_username)
            split_type = request.POST.get('split_type', 'EQUAL')
            
            member_data = []
            members = group.members.all()
            for m in members:
                # Get value from dynamic input
                val = request.POST.get(f'split_val_{m.id}')
                if val:
                    member_data.append({'user': m, 'value': float(val)})
                elif split_type == 'EQUAL':
                     member_data.append({'user': m})
            
            TransactionService.create_expense(
                payer=payer,
                amount=amount,
                description=description,
                split_type=split_type,
                member_data=member_data,
                group=group
            )
            # Return success message or re-render
            # Using HTMX, we might want to close modal and refresh list.
            # Returning a script to close modal and trigger refresh is easiest for now.
            return HttpResponse("""
                <div class="fixed top-4 right-4 bg-green-500 text-white px-4 py-2 rounded shadow-lg animate-fade-in-out">
                    Expense Added!
                </div>
                <script>
                    document.getElementById('add-expense-modal').remove();
                    htmx.ajax('GET', '/groups/{}/', '#main-content');
                </script>
            """.format(group_id))

        else:
            # Legacy P2P Logic
            credit_username = request.POST.get('credit_user')
            credit_user = User.objects.get(username=credit_username)
            date_str = request.POST.get('due_date') 
            
            due_date = None
            if date_str:
                from django.utils.dateparse import parse_date
                import datetime
                from django.utils import timezone
                parsed_date = parse_date(date_str)
                if parsed_date:
                    due_date = timezone.make_aware(datetime.datetime.combine(parsed_date, datetime.time.max))

            TransactionService.create_transaction(
                debit_user=credit_user, 
                credit_user=request.user, 
                amount=amount,
                transaction_type='EXPENSE',
                due_date=due_date
            )
            return HttpResponse("Transaction Added")
        
    except Exception as e:
        return HttpResponseBadRequest(str(e))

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
def create_group(request):
    """
    HTMX: Create a new group.
    """
    try:
        name = request.POST.get('name')
        member_ids = request.POST.getlist('members') # Expecting list of IDs
        
        if not name:
            return HttpResponseBadRequest("Group name required")
            
        group = Group.objects.create(name=name)
        group.members.add(request.user) # Add self
        
        if member_ids:
            group.members.add(*member_ids)
            
        # Return the new group list item for the sidebar
        return render(request, 'core/partials/sidebar_group_item.html', {'group': group})
    except Exception as e:
         return HttpResponseBadRequest(str(e))

@login_required
def group_detail(request, group_id):
    """
    HTMX: Returns the dashboard content filtered for a specific group.
    """
    group = get_object_or_404(Group, pk=group_id, members=request.user)
    expenses = group.expenses.order_by('-created_at')
    groups = request.user.expense_groups.all()
    
    context = {
        'group': group,
        'expenses': expenses,
        'user': request.user,
        'groups': groups
    }
    return render(request, 'core/group_detail.html', context)

@login_required
def group_add_expense(request, group_id):
    """
    Renders the Add Expense form for a group.
    """
    group = get_object_or_404(Group, pk=group_id, members=request.user)
    context = {
        'group': group,
        'members': group.members.all()
    }
    return render(request, 'core/partials/add_expense_modal.html', context)

@login_required
def get_split_form(request):
    """
    HTMX: Returns the specific input fields based on Split Type.
    """
    split_type = request.GET.get('split_type')
    group_id = request.GET.get('group_id')
    group = get_object_or_404(Group, pk=group_id)
    members = group.members.all()
    
    context = {
        'split_type': split_type,
        'members': members,
        'group': group
    }
    return render(request, 'core/partials/split_inputs.html', context)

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
