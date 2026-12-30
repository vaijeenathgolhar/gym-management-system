from datetime import timedelta
from django.core.management.base import BaseCommand
from django.core.mail import send_mail
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from gym.models import Member, Subscription, Invoice, Payment, Notification, NotificationConsent, Visit
from gym.views import net_paid

def consent(member):
    return NotificationConsent.objects.filter(member=member).order_by('-pk').first()

def enqueue(member,key,subject,body):
    c=consent(member)
    if c and c.opted_in:
        Notification.objects.get_or_create(key=key,defaults=dict(member=member,subject=subject,body=body,next_attempt=timezone.now()))

def renewed(s):
    return Subscription.objects.filter(member=s.member,cancelled=False,start__gt=s.end).exists()

def still_relevant(n):
    parts=n.key.split(':'); today=timezone.localdate()
    if parts[0]=='expiry':
        s=Subscription.objects.filter(pk=parts[1],member=n.member,cancelled=False,end__gte=today).first()
        return bool(s and str(s.end)==parts[2] and not renewed(s))
    if parts[0]=='due':
        i=Invoice.objects.filter(pk=parts[1],subscription__member=n.member,subscription__cancelled=False,due__lte=today).first()
        return bool(i and net_paid(Payment.objects.filter(invoice=i))<i.amount)
    return True

class Command(BaseCommand):
    help='Queue reminders; optionally send via configured SMTP. Run one worker only.'
    def add_arguments(self,p): p.add_argument('--send',action='store_true')
    def handle(self,*args,**opts):
        today=timezone.localdate()
        for s in Subscription.objects.filter(cancelled=False,start__lte=today,end__gte=today,end__lte=today+timedelta(days=7)).select_related('member'):
            if not renewed(s) and (s.end-today).days in (0,1,7): enqueue(s.member,f'expiry:{s.pk}:{s.end}:{today}','Membership expiry','Your gym membership is approaching its end date. Contact the gym to renew.')
        for i in Invoice.objects.filter(due__lte=today).select_related('subscription__member'):
            if not i.subscription.cancelled and (today-i.due).days%7==0 and net_paid(Payment.objects.filter(invoice=i))<i.amount:
                enqueue(i.subscription.member,f'due:{i.pk}:{today}','Membership payment reminder','Please contact the gym about your outstanding membership balance.')
        for m in Member.objects.filter(subscription__cancelled=False,subscription__start__lte=today,subscription__end__gte=today).distinct():
            if m.subscription_set.filter(freezes__start__lte=today,freezes__end__gte=today,cancelled=False).exists(): continue
            last=m.visit_set.order_by('-check_in').first()
            anchor=timezone.localtime(last.check_in).date() if last else m.joined
            if (today-anchor).days==7: enqueue(m,f'missed:{m.pk}:{anchor}','Gym visit reminder','We look forward to seeing you again at the gym.')
        for m in Member.objects.filter(birthday__month=today.month,birthday__day=today.day):
            c=consent(m)
            if c and c.birthday_reminders:
                enqueue(m,f'birthday:{m.pk}:{today.year}','Happy birthday','Wishing you a happy birthday from your gym.')
        if not opts['send']: return
        if not settings.EMAIL_HOST or not settings.DEFAULT_FROM_EMAIL: self.stderr.write('SMTP not configured; queue retained'); return
        for pk in Notification.objects.filter(status='pending',next_attempt__lte=timezone.now()).values_list('pk',flat=True).iterator():
            with transaction.atomic():
                n=Notification.objects.select_for_update(skip_locked=True).filter(pk=pk,status='pending',next_attempt__lte=timezone.now()).first()
                if not n: continue
                c=consent(n.member)
                if not still_relevant(n) or not c or not c.opted_in or (n.key.startswith('birthday:') and not c.birthday_reminders): n.status='suppressed'; n.save(update_fields=['status']); continue
                n.attempts+=1
                try:
                    if send_mail(n.subject,n.body,settings.DEFAULT_FROM_EMAIL,[c.email],fail_silently=False)!=1: raise RuntimeError('SMTP did not accept message')
                except Exception:
                    n.status='failed' if n.attempts>=5 else 'pending'; n.next_attempt=timezone.now()+timedelta(minutes=5*2**(n.attempts-1))
                else: n.status='sent'; n.sent_at=timezone.now()
                n.save(update_fields=['attempts','status','next_attempt','sent_at'])
