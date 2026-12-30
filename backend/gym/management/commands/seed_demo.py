import os
from datetime import timedelta
from django.conf import settings
from django.contrib.auth.models import User, Group
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from gym.models import Branch, Member, Plan, Subscription, Invoice

class Command(BaseCommand):
    help = 'Create synthetic demo records in an empty local development database.'

    @transaction.atomic
    def handle(self, *args, **options):
        password = os.getenv('DEMO_PASSWORD', '')
        if not settings.DEBUG or len(password) < 12:
            raise CommandError('Requires DEBUG=1 and DEMO_PASSWORD of at least 12 characters')
        if User.objects.exists() or Branch.objects.exists() or Member.objects.exists():
            raise CommandError('Demo seed requires an empty database')
        accounts = {}
        for role in ('owner', 'frontdesk', 'trainer', 'member'):
            user = User.objects.create_user('demo_'+role, password=password)
            user.groups.add(Group.objects.get_or_create(name=role)[0])
            accounts[role] = user
        branch = Branch.objects.create(name='Demo gym')
        member = Member.objects.create(branch=branch, user=accounts['member'], trainer=accounts['trainer'], name='Sample Member', phone='0000000000')
        plan = Plan.objects.create(name='Demo monthly', days=30, price=1500)
        today = timezone.localdate()
        sub = Subscription.objects.create(member=member, plan=plan, start=today, end=today+timedelta(days=29), price=plan.price)
        Invoice.objects.create(subscription=sub, amount=plan.price, due=today)
        self.stdout.write('Created demo_owner, demo_frontdesk, demo_trainer, demo_member')
