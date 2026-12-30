from django.test import TestCase
from django.contrib.auth.models import User, Group
from rest_framework.test import APIClient
from .models import Branch,Member
class AccessTests(TestCase):
    def test_member_isolation(self):
        b=Branch.objects.create(name='Demo'); g=Group.objects.create(name='member'); u=User.objects.create_user('demo'); u.groups.add(g)
        Member.objects.create(branch=b,user=u,name='Own',phone='100'); Member.objects.create(branch=b,name='Other',phone='200')
        c=APIClient(); c.force_authenticate(u); r=c.get('/api/members/'); self.assertEqual(r.status_code,200); self.assertEqual(len(r.data),1)
        from uuid import uuid4
        from django.utils import timezone
        from .models import Plan,Subscription,Invoice,Payment
        today=timezone.localdate(); plan=Plan.objects.create(name='Demo',days=30,price=100)
        payments=[]
        for member in Member.objects.order_by('phone'):
            sub=Subscription.objects.create(member=member,plan=plan,start=today,end=today,price=100)
            invoice=Invoice.objects.create(subscription=sub,amount=100,due=today)
            payments.append(Payment.objects.create(invoice=invoice,amount=100,mode='cash',reference=uuid4(),received_by=u))
        own,other=payments
        r=c.get('/api/fee-records/'); self.assertEqual(r.status_code,200)
        self.assertEqual([row['id'] for row in r.data],[own.pk])
        for path in ('','receipt/','printable/'):
            self.assertEqual(c.get(f'/api/fee-records/{other.pk}/{path}').status_code,404)
        self.assertEqual(c.post('/api/fee-records/',{},format='json').status_code,403)
    def test_anonymous_denied(self):
        self.assertEqual(APIClient().get('/api/members/').status_code,403)

from datetime import timedelta
from django.utils import timezone
from .models import Plan, Subscription, Freeze

class LifecycleTests(TestCase):
    def setUp(self):
        self.client=APIClient(); self.client.force_authenticate(User.objects.create_superuser('owner',password='test-only'))
        self.member=Member.objects.create(branch=Branch.objects.create(name='Demo'),name='Test',phone='123')
        self.today=timezone.localdate()
        self.sub=Subscription.objects.create(member=self.member,plan=Plan.objects.create(name='Monthly',days=30,price=1000),start=self.today,end=self.today+timedelta(days=29),price=1000)
    def test_freeze_duplicate_and_attendance(self):
        url=f'/api/subscriptions/{self.sub.pk}/freeze/'
        data={'start':str(self.today),'end':str(self.today+timedelta(days=1)),'reason':'Travel'}
        self.assertEqual(self.client.post(url,data,format='json').status_code,200)
        self.assertEqual(self.client.post(url,data,format='json').status_code,400)
        self.sub.refresh_from_db(); self.assertEqual(self.sub.end,self.today+timedelta(days=31))
        self.assertEqual(Freeze.objects.count(),1)
        self.assertEqual(self.client.post('/api/visits/',{'member':self.member.pk}).status_code,400)
    def test_dashboard(self):
        self.assertEqual(self.client.get('/api/dashboard/').data['active_members'],1)

class BillingTests(LifecycleTests):
    def test_split_fee_and_renew(self):
        from .models import Invoice, Payment
        from uuid import uuid4
        invoice=Invoice.objects.create(subscription=self.sub,amount=1000,due=self.today)
        base=f'/api/subscriptions/{self.sub.pk}/'
        self.assertEqual(self.client.post(base+'installments/',{'items':[{'amount':'500','due':str(self.today)},{'amount':'500','due':str(self.today+timedelta(days=7))}]},format='json').status_code,200)
        data={'invoice':invoice.pk,'amount':'500.00','mode':'cash','reference':str(uuid4())}
        r=self.client.post('/api/fee-records/',data,format='json'); self.assertEqual(r.status_code,201)
        self.assertEqual(self.client.post('/api/fee-records/',data,format='json').status_code,200)
        self.assertEqual(Payment.objects.count(),1)
        self.assertEqual(self.client.post(f'/api/fee-records/{r.data["id"]}/refund/',{'amount':'100','reason':'Correction','reference':str(uuid4())},format='json').status_code,404)
        self.assertEqual(self.client.get('/api/dashboard/').data['outstanding_total'],500)
        self.assertEqual(self.client.post(base+'renew/',{},format='json').status_code,201)

class TrainingAccessTests(TestCase):
    def test_trainer_cannot_write_other_member(self):
        b=Branch.objects.create(name='Demo'); u=User.objects.create_user('trainer'); u.groups.add(Group.objects.create(name='trainer'))
        own=Member.objects.create(branch=b,trainer=u,name='Own',phone='301'); other=Member.objects.create(branch=b,name='Other',phone='302')
        c=APIClient(); c.force_authenticate(u)
        data={'member':other.pk,'kind':'workout','title':'Plan','instructions':'Demo','approved':True}
        self.assertEqual(c.post('/api/training/',data,format='json').status_code,403)
        data['member']=own.pk
        self.assertEqual(c.post('/api/training/',data,format='json').status_code,201)
    def test_member_cannot_prescribe(self):
        b=Branch.objects.create(name='Demo'); u=User.objects.create_user('member'); u.groups.add(Group.objects.create(name='member')); m=Member.objects.create(branch=b,user=u,name='Own',phone='303')
        c=APIClient(); c.force_authenticate(u)
        self.assertEqual(c.post('/api/training/',{'member':m.pk,'kind':'diet','title':'Plan','instructions':'Demo','approved':True},format='json').status_code,403)
        self.assertEqual(c.post('/api/progress/',{'member':m.pk,'date':str(timezone.localdate()),'weight':'60'},format='json').status_code,201)

class OperationsTests(LifecycleTests):
    def test_lead_conversion_replay(self):
        from .models import Lead
        lead=Lead.objects.create(name='Prospect',phone='456')
        url=f'/api/leads/{lead.pk}/convert/'
        a=self.client.post(url,{'branch':self.member.branch_id},format='json')
        b=self.client.post(url,{'branch':self.member.branch_id},format='json')
        self.assertEqual(a.status_code,201); self.assertEqual(b.status_code,200)
        self.assertEqual(a.data,b.data)
    def test_queue_deduplication(self):
        from .models import Notification,NotificationConsent
        from .management.commands.reminders import enqueue
        enqueue(self.member,'test','subject','body'); self.assertEqual(Notification.objects.count(),0)
        NotificationConsent.objects.create(member=self.member,email='demo@example.com',opted_in=True)
        for _ in range(2): enqueue(self.member,'test','subject','body')
        self.assertEqual(Notification.objects.count(),1)

from django.test import TestCase, override_settings
from django.core.cache import cache

@override_settings(SECURE_SSL_REDIRECT=False)
class SecurityRegressionTests(TestCase):
    def setUp(self): cache.clear()
    def tearDown(self): cache.clear()
    def test_session_is_not_cacheable(self):
        response = self.client.get('/api/session/')
        self.assertIn('no-store', response['Cache-Control'])
        self.assertEqual(response['X-Frame-Options'], 'DENY')
    def test_login_throttles(self):
        for _ in range(15):
            self.assertEqual(self.client.post('/api/login/', '{}', content_type='application/json').status_code, 400)
        self.assertEqual(self.client.post('/api/login/', '{}', content_type='application/json').status_code, 429)

class WorkspaceTests(LifecycleTests):
    def test_member_pass_single_use(self):
        u=User.objects.create_user('pass-member'); u.groups.add(Group.objects.get_or_create(name='member')[0]); self.member.user=u; self.member.save()
        c=APIClient(); c.force_authenticate(u)
        self.assertEqual(c.get('/api/workspace/').data['members'],1)
        token=c.post('/api/attendance-token/',{},format='json').data['token']
        self.assertEqual(c.post('/api/attendance-redeem/',{'token':token},format='json').status_code,403)
        self.assertEqual(self.client.post('/api/attendance-redeem/',{'token':token},format='json').status_code,201)
        self.assertEqual(self.client.post('/api/attendance-redeem/',{'token':token},format='json').status_code,400)

class ReleaseTests(TestCase):
    def test_demo_seed_is_guarded_and_repeat_safe(self):
        from django.core.management import call_command, CommandError
        from unittest.mock import patch
        with patch.dict('os.environ', {'DEMO_PASSWORD':'synthetic-test-password'}):
            with override_settings(DEBUG=False):
                with self.assertRaises(CommandError): call_command('seed_demo')
            with override_settings(DEBUG=True):
                call_command('seed_demo')
                self.assertEqual(User.objects.count(),4)
                with self.assertRaises(CommandError): call_command('seed_demo')
    def test_distinct_attendance_tokens(self):
        u=User.objects.create_user('token-user'); u.groups.add(Group.objects.create(name='member'))
        Member.objects.create(branch=Branch.objects.create(name='Demo'),user=u,name='Test',phone='999')
        c=APIClient(); c.force_authenticate(u)
        a=c.post('/api/attendance-token/',{},format='json').data['token']
        b=c.post('/api/attendance-token/',{},format='json').data['token']
        self.assertNotEqual(a,b)

class ReleaseFixTests(LifecycleTests):
    def test_fee_receipt_and_removed_refund(self):
        from uuid import uuid4
        from .models import Invoice, Refund
        invoice=Invoice.objects.create(subscription=self.sub,amount=1000,due=self.today)
        p=self.client.post('/api/fee-records/',{'invoice':invoice.pk,'amount':'500','mode':'cash','reference':str(uuid4())},format='json')
        self.assertEqual(p.status_code,201)
        self.assertEqual(self.client.post(f'/api/fee-records/{p.data["id"]}/refund/',{},format='json').status_code,404)
        self.assertEqual(Refund.objects.count(),0)
        self.assertContains(self.client.get(f'/api/fee-records/{p.data["id"]}/printable/'),'Gym membership fee receipt')
    def test_invalid_plan(self):
        self.assertEqual(self.client.post('/api/plans/',{'name':'Invalid','days':0,'price':'-1'},format='json').status_code,400)

class TrainerAssignmentTests(TestCase):
    def test_assignment_history_and_permissions(self):
        from .models import TrainerAssignment
        owner=User.objects.create_superuser('assignment-owner',password='test-only')
        group=Group.objects.create(name='trainer')
        trainer=User.objects.create_user('assignment-trainer'); trainer.groups.add(group)
        member=Member.objects.create(branch=Branch.objects.create(name='Assignment'),name='Member',phone='777')
        c=APIClient(); c.force_authenticate(trainer)
        self.assertEqual(c.get('/api/trainer-assignment/').status_code,403)
        c.force_authenticate(owner)
        url='/api/trainer-assignment/'
        self.assertEqual(c.post(url,{'member':member.pk,'trainer':trainer.pk},format='json').status_code,200)
        self.assertEqual(c.post(url,{'member':member.pk,'trainer':trainer.pk},format='json').data['changed'],False)
        self.assertEqual(c.post(url,{'member':member.pk,'trainer':None},format='json').status_code,200)
        member.refresh_from_db(); self.assertIsNone(member.trainer_id)
        self.assertEqual(TrainerAssignment.objects.count(),1)
        self.assertIsNotNone(TrainerAssignment.objects.get().ended)

class TemplateTests(TestCase):
    def test_approval_and_copy(self):
        from .models import Training, TrainingItem
        c=APIClient(); c.force_authenticate(User.objects.create_superuser('templateowner',password='test-only'))
        m=Member.objects.create(branch=Branch.objects.create(name='Template branch'),name='Member',phone='888')
        r=c.post('/api/templates/',{'title':'Basic','kind':'workout','instructions':'Review first','items':[{'day':1,'description':'Squat','sets':3,'reps':10}]},format='json')
        self.assertEqual(r.status_code,201); url=f"/api/templates/{r.data['id']}/"
        self.assertEqual(c.post(url+'assign/',{'members':[m.pk]},format='json').status_code,400)
        self.assertEqual(c.post(url+'approve/',{},format='json').status_code,200)
        self.assertEqual(c.post(url+'assign/',{'members':[m.pk]},format='json').status_code,201)
        self.assertFalse(Training.objects.get(member=m).approved)
        self.assertEqual(TrainingItem.objects.get(training__member=m).sets,3)

class RecurringExpenseTests(TestCase):
    def test_current_period_is_idempotent(self):
        from django.core.management import call_command
        from .models import RecurringExpense, Expense, ExpenseOccurrence
        RecurringExpense.objects.create(category='Rent',amount=1000,start=timezone.localdate().replace(day=1))
        call_command('recurring_expenses')
        call_command('recurring_expenses')
        self.assertEqual(Expense.objects.count(),1)
        self.assertEqual(ExpenseOccurrence.objects.count(),1)

class ProtectionTests(TestCase):
    def test_totp_vector(self):
        from .protection import totp, matching_counter
        import base64
        secret=base64.b32encode(b'12345678901234567890').decode()
        self.assertEqual(totp(secret,1),'287082')
        self.assertEqual(matching_counter(secret,'287082',59),1)
        self.assertIsNone(matching_counter(secret,'bad',59))

class ReleaseSecurityTests(TestCase):
    def test_unassigned_account_cannot_sign_in(self):
        User.objects.create_user('unassigned', password='test-only-password')
        c=APIClient()
        self.assertEqual(c.post('/api/login/', {'username':'unassigned','password':'test-only-password'}, format='json').status_code,403)
        self.assertFalse(c.get('/api/session/').json()['authenticated'])

    def test_malformed_attendance_token(self):
        c=APIClient(); c.force_authenticate(User.objects.create_superuser('token-owner',password='test-only'))
        for token in [None, 42, {}, 'x'*2049]:
            self.assertEqual(c.post('/api/attendance-redeem/', {'token':token},format='json').status_code,400)

    def test_health_fields_encrypted_at_rest(self):
        from django.db import connection
        from .models import HealthConsent
        member=Member.objects.create(branch=Branch.objects.create(name='Encryption test'),name='Synthetic',phone='91919')
        row=HealthConsent.objects.create(member=member,conditions='synthetic condition',consent=True)
        with connection.cursor() as cursor:
            cursor.execute('SELECT conditions FROM gym_healthconsent WHERE id = %s',[row.pk])
            raw=cursor.fetchone()[0]
        self.assertNotEqual(raw,'synthetic condition')
        row.refresh_from_db(); self.assertEqual(row.conditions,'synthetic condition')

class OperationalFixTests(LifecycleTests):
    def test_stale_visit(self):
        from .models import Visit, Audit
        v=Visit.objects.create(member=self.member)
        Visit.objects.filter(pk=v.pk).update(check_in=timezone.now()-timedelta(days=1))
        self.assertEqual(self.client.post('/api/visits/',{'member':self.member.pk}).status_code,201)
        v.refresh_from_db(); self.assertEqual(v.check_out,v.check_in)
        self.assertTrue(Audit.objects.filter(action='visit:auto_close_unknown',object_id=str(v.pk)).exists())
        self.assertEqual(self.client.post('/api/visits/',{'member':self.member.pk}).status_code,400)
    def test_cancelled_dues(self):
        from .models import Invoice
        Invoice.objects.create(subscription=self.sub,amount=1000,due=self.today)
        self.sub.cancelled=True; self.sub.save()
        self.assertEqual(self.client.get('/api/dashboard/').data['outstanding_total'],0)
    def test_member_account_and_approval(self):
        from .models import Training
        r=self.client.post('/api/accounts/',{'username':'newmember','password':'Strong-test!936','role':'member','member':self.member.pk},format='json')
        self.assertEqual(r.status_code,201)
        self.member.refresh_from_db(); self.assertTrue(self.member.user.check_password('Strong-test!936'))
        t=Training.objects.create(member=self.member,kind='workout',title='Squats',instructions='Practice',approved=False)
        member=APIClient(); member.force_authenticate(self.member.user)
        self.assertEqual(len(member.get('/api/training/').data),0)
        self.assertEqual(self.client.post(f'/api/training/{t.pk}/approve/',{}).status_code,200)
        self.assertEqual(len(member.get('/api/training/').data),1)
        self.assertEqual(member.get('/api/accounts/').status_code,403)
    def test_renewal_suppresses_expiry(self):
        from .models import Notification
        from .management.commands.reminders import still_relevant
        n=Notification(member=self.member,key=f'expiry:{self.sub.pk}:{self.sub.end}:{self.today}')
        self.assertTrue(still_relevant(n))
        Subscription.objects.create(member=self.member,plan=self.sub.plan,start=self.sub.end+timedelta(days=1),end=self.sub.end+timedelta(days=30),price=1000)
        self.assertFalse(still_relevant(n))
    def test_edit_and_labels(self):
        r=self.client.patch(f'/api/members/{self.member.pk}/',{'phone':'999'},format='json')
        self.assertEqual(r.status_code,200); self.assertEqual(r.data['branch_label'],'Demo')
        self.assertEqual(r.data['phone'],'999')

class ApprovalInvoiceRegressionTests(LifecycleTests):
    def test_item_changes_require_reapproval(self):
        from .models import Training, TrainingItem, Audit
        trainer=User.objects.create_user('review-trainer'); trainer.groups.add(Group.objects.create(name='trainer'))
        member=User.objects.create_user('review-member'); member.groups.add(Group.objects.create(name='member'))
        self.member.trainer=trainer; self.member.user=member; self.member.save()
        t=Training.objects.create(member=self.member,kind='workout',title='Review',instructions='Test',approved=True)
        c=APIClient(); c.force_authenticate(trainer)
        m=APIClient(); m.force_authenticate(member)
        r=c.post('/api/training-items/',{'training':t.pk,'day':1,'description':'Squat','sets':2,'reps':8},format='json')
        self.assertEqual(r.status_code,201); t.refresh_from_db(); self.assertFalse(t.approved)
        self.assertEqual(m.get('/api/training-items/').data,[])
        self.assertEqual(c.post(f'/api/training/{t.pk}/approve/',{}).status_code,403)
        self.assertEqual(self.client.post(f'/api/training/{t.pk}/approve/',{}).status_code,200)
        self.assertEqual(len(m.get('/api/training-items/').data),1)
        url=f'/api/training-items/{r.data["id"]}/'
        self.assertEqual(c.patch(url,{'reps':0},format='json').status_code,400)
        t.refresh_from_db(); self.assertTrue(t.approved)
        self.assertEqual(c.patch(url,{'reps':10},format='json').status_code,200)
        t.refresh_from_db(); self.assertFalse(t.approved)
        self.assertEqual(m.get('/api/training-items/').data,[])
        self.assertEqual(Audit.objects.filter(action='invalidate:training',object_id=str(t.pk)).count(),2)
        self.assertEqual(c.delete(url).status_code,405)
    def test_invoice_options_include_installment_details(self):
        from .models import Invoice, Payment
        from uuid import uuid4
        a=Invoice.objects.create(subscription=self.sub,amount=400,due=self.today)
        b=Invoice.objects.create(subscription=self.sub,amount=600,due=self.today+timedelta(days=7))
        Payment.objects.create(invoice=a,amount=100,mode='cash',reference=uuid4(),received_by=User.objects.get(username='owner'))
        rows={r['id']:r for r in self.client.get('/api/invoices/').data}
        self.assertEqual(rows[a.pk]['outstanding'],'300.00')
        self.assertEqual(rows[b.pk]['outstanding'],'600.00')
        self.assertEqual(rows[a.pk]['subscription_label'],rows[b.pk]['subscription_label'])
        self.assertNotEqual(rows[a.pk]['due'],rows[b.pk]['due'])
        self.sub.cancelled=True; self.sub.save()
        self.assertEqual(self.client.post('/api/fee-records/',{'invoice':b.pk,'amount':'100','mode':'cash','reference':str(uuid4())},format='json').status_code,400)
