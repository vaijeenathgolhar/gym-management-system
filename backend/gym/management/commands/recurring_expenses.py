from calendar import monthrange
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from gym.models import RecurringExpense, Expense, ExpenseOccurrence

class Command(BaseCommand):
    help = 'Record current-month recurring expenses after their scheduled day; no historical backfill.'
    def handle(self, *args, **options):
        today = timezone.localdate()
        period = today.replace(day=1)
        count = 0
        for pk in RecurringExpense.objects.filter(active=True,start__lte=today).values_list('pk',flat=True):
            with transaction.atomic():
                rule = RecurringExpense.objects.select_for_update().get(pk=pk)
                if not rule.active or rule.start > today: continue
                due = period.replace(day=min(rule.start.day,monthrange(today.year,today.month)[1]))
                if due > today or ExpenseOccurrence.objects.filter(rule=rule,period=period).exists(): continue
                expense = Expense.objects.create(category=rule.category,amount=rule.amount,date=due,note=rule.note)
                ExpenseOccurrence.objects.create(rule=rule,period=period,expense=expense)
                count += 1
        self.stdout.write(f'Created {count} recurring expenses')
