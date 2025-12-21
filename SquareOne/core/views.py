"""
Core Application Views
Handles HTTP requests, interacts with services/selectors, and renders templates or returns JSON responses for the UI.
"""
from django.shortcuts import render, get_object_or_404, redirect
from django.http import HttpResponse, HttpResponseBadRequest
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required
from .services import TransactionService
from .selectors import get_net_balances, get_profile, get_active_promises, get_heatmap_data, get_recent_transactions, get_user_network_stats
from django.contrib.auth.models import User
from .models import Promise, Group
from django.db.models import Q
from django.http import JsonResponse
from .integrations.recovery_advisor import get_advisor
from .integrations.data_export import get_user_risk_profile_flat

def get_sidebar_context(user):
    """
    Returns context for the sidebar.
    """
    groups = user.expense_groups.all().order_by('-created_at')[:3]
    
    # Latest 3 active promises (either role)
    promises = Promise.objects.filter(
        (Q(lender=user) | Q(borrower=user)) & ~Q(status=Promise.State.SETTLED)
    ).order_by('-created_at')[:3]
    
    # Top 3 Synergies
    synergies = get_user_network_stats(user)[:3]
    
    return {
        'sidebar_groups': groups,
        'sidebar_promises': promises,
        'sidebar_synergies': synergies
    }

@login_required
def dashboard(request):


    user = request.user
    raw_balances = get_net_balances(user)
    
    # Enrich balances with User objects
    balance_user_ids = raw_balances.keys()
    balance_users = User.objects.filter(id__in=balance_user_ids)
    user_map = {u.id: u for u in balance_users}
    
    # Create dict: {User_obj: amount}
    balances = {user_map[uid]: amt for uid, amt in raw_balances.items() if uid in user_map}

    # Calculate Totals
    total_receivables = sum(amt for amt in balances.values() if amt > 0)
    total_payables = sum(amt for amt in balances.values() if amt < 0)
    net_balance = total_receivables + total_payables

    profile = get_profile(user)

    # [INTEGRATION] AI Recovery Advisor
    # We simulate 'How would the system treat me?' using Total Payables
    advisor = get_advisor()
    # Mock features for the context of a general dashboard view
    user_features = {
        'reliability_rating': getattr(profile, 'reliability_rating', 100),
    }
    # Pass total debt as the 'amount' context
    recovery_suggestion = advisor.get_recommendation(user_features, float(total_payables))

    
    context = {
        'profile': profile,
        'recovery_suggestion': recovery_suggestion, # AI Injection
        'balances': balances,

        'heatmap': get_heatmap_data(user),
        'transactions': get_recent_transactions(user),
        'total_receivables': total_receivables,
        'total_payables': total_payables,
        'net_balance': net_balance,
        'base_template': 'core/partials/base_partial.html' if request.headers.get('HX-Request') else 'core/base.html'
    }
    context.update(get_sidebar_context(user))
    
    return render(request, 'core/dashboard.html', context)

@login_required
@require_POST
def add_transaction(request):


    try:
        # Common fields
        amount = float(request.POST.get('amount'))
        description = request.POST.get('description', 'Expense')
        
        if amount <= 0:
            return HttpResponse('<div class="bg-red-500/10 border border-red-500/50 p-3 rounded text-red-500 text-sm font-bold text-center">Amount must be positive</div>')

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
                val = request.POST.get(f'split_value_{m.id}')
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
        return HttpResponse(f'<div class="bg-red-500/10 border border-red-500/50 p-3 rounded text-red-500 text-sm font-bold text-center">Error: {str(e)}</div>')

@login_required
@require_POST
def settle_debt(request):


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
        
        return redirect('dashboard')

    except Exception as e:
        return HttpResponseBadRequest(str(e))

@login_required
@require_POST
def create_group(request):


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

    group = get_object_or_404(Group, pk=group_id, members=request.user)
    expenses = group.expenses.order_by('-created_at')
    
    base_template = 'core/partials/base_partial.html' if request.headers.get('HX-Request') else 'core/base.html'
    
    context = {
        'group': group,
        'expenses': expenses,
        'user': request.user,
        'base_template': base_template
    }
    context.update(get_sidebar_context(request.user))
    
    return render(request, 'core/group_detail.html', context)

@login_required
def group_list(request):



    groups = request.user.expense_groups.all().order_by('-created_at')
    base_template = 'core/partials/base_partial.html' if request.headers.get('HX-Request') else 'core/base.html'
    
    context = {
        'groups': groups,
        'base_template': base_template
    }
    context.update(get_sidebar_context(request.user))
    return render(request, 'core/group_list.html', context)

@login_required
def promise_list(request):



    promises = get_active_promises(request.user)
    
    # [INTEGRATION] Inject Recovery Advisor Recommendations
    # Data Science 'Next Best Action' Socket
    from .integrations.recovery_advisor import get_advisor
    advisor = get_advisor()
    
    # Attach recommendations to 'received' promises (Credits)
    # Note: We are modifying the queryset results on the fly for display.
    # In a larger app, this might be done in the Service layer or a specific Serializer.
    for p in promises['received']:
        # Mock feature set passed to ML model
        user_features = {
            'reliability_rating': getattr(p.borrower.profile, 'reliability_rating', 0),
            # Add more features as needed: 'days_overdue': p.days_overdue, etc.
        }
        # Dynamically attach attribute for template
        p.recommended_action = advisor.get_recommendation(user_features, float(p.amount))

    base_template = 'core/partials/base_partial.html' if request.headers.get('HX-Request') else 'core/base.html'
    
    context = {
        'promises': promises,
        'base_template': base_template
    }
    context.update(get_sidebar_context(request.user))
    # context.update(get_sidebar_context(request.user)) # Removed duplicate call
    return render(request, 'core/promise_list.html', context)

@login_required
def synergy_list(request):



    stats = get_user_network_stats(request.user)
    base_template = 'core/partials/base_partial.html' if request.headers.get('HX-Request') else 'core/base.html'
    
    context = {
        'synergy_stats': stats,
        'base_template': base_template
    }
    context.update(get_sidebar_context(request.user))
    return render(request, 'core/synergy_list.html', context)

@login_required
def group_add_expense(request, group_id):



    group = get_object_or_404(Group, pk=group_id, members=request.user)
    context = {
        'group': group,
        'members': group.members.all()
    }
    return render(request, 'core/partials/add_expense_modal.html', context)

@login_required
def get_add_member_form(request, group_id):



    group = get_object_or_404(Group, pk=group_id, members=request.user)
    return render(request, 'core/partials/add_member_modal.html', {'group': group})

@login_required
@require_POST
def add_group_member(request, group_id):


    try:
        group = get_object_or_404(Group, pk=group_id, members=request.user)
        username = request.POST.get('username')
        
        user_to_add = User.objects.get(username=username)
        group.members.add(user_to_add)
        
        return HttpResponse("Member Added")
        
    except User.DoesNotExist:
        return HttpResponseBadRequest("User not found")
    except Exception as e:
        return HttpResponseBadRequest(str(e))

@login_required
def get_split_form(request):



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

    from .services import ExtensionService
    promise = get_object_or_404(Promise, pk=promise_id, lender=request.user)
    
    if promise.status == Promise.State.EXTENSION_REQUESTED:
        ExtensionService.process_rejection(promise)
        return HttpResponse('<span class="text-red-500 font-bold">Rejected</span>')
    return HttpResponseBadRequest("Invalid state")

@login_required
@require_POST
def delete_group(request, group_id):

    group = get_object_or_404(Group, pk=group_id)
    # Authorization check
    if request.user not in group.members.all():
         return HttpResponseBadRequest("Not authorized")
         
    group.delete()
    
    # Redirect to group list
    response = HttpResponse("")
    response['HX-Redirect'] = '/groups/' 
    return response

def signup(request):


    if request.method == 'POST':
        from .forms import SignUpForm
        from django.contrib.auth import login
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('dashboard')
    else:
        from .forms import SignUpForm
        form = SignUpForm()
    return render(request, 'registration/signup.html', {'form': form})

@login_required
def debug_analytics_view(request):
    """
    Temporary Integration QA View
    Exposes the raw Data Mart JSON for verification.
    """
    data = get_user_risk_profile_flat(request.user.id)
    return JsonResponse(data)
