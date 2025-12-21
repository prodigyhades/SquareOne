"""
Admin Interface Configuration
Registers models with the Django Admin site, allowing for easy database management by administrators.
"""
from django.contrib import admin
from .models import Profile, Relationship, LedgerEntry, Promise, Expense, Group

@admin.register(Group)
class GroupAdmin(admin.ModelAdmin):
    list_display = ('name', 'created_at')
    filter_horizontal = ('members',)

@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ('description', 'amount', 'payer', 'group', 'split_type', 'created_at')
    list_filter = ('split_type', 'group')


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'reliability_rating', 'empathy_index', 'sybil_flag')
    search_fields = ('user__username',)

@admin.register(Relationship)
class RelationshipAdmin(admin.ModelAdmin):
    list_display = ('user_a', 'user_b', 'synergy_score', 'forgiveness_count')

@admin.register(LedgerEntry)
class LedgerEntryAdmin(admin.ModelAdmin):
    list_display = ('debit_user', 'credit_user', 'amount', 'transaction_type', 'timestamp')
    list_filter = ('transaction_type',)
    readonly_fields = ('debit_user', 'credit_user', 'amount', 'transaction_type', 'timestamp') 
    # Immutable (mostly) in admin too, though readonly_fields doesn't stop superusers from strictly "editing" if they try hard, but it hides inputs.

@admin.register(Promise)
class PromiseAdmin(admin.ModelAdmin):
    list_display = ('borrower', 'lender', 'amount', 'status', 'days_overdue', 'original_due_date')
    list_filter = ('status',)
    readonly_fields = ('days_overdue',)
