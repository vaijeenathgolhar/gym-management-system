from datetime import timedelta
from decimal import Decimal, InvalidOperation
from django.contrib.auth import authenticate, login, logout
from django.views.decorators.csrf import ensure_csrf_cookie, csrf_protect
from django.http import JsonResponse, HttpResponse
import csv
from uuid import UUID
from django.db import transaction, IntegrityError
from django.db.models import Sum, Q
from django.utils import timezone
from rest_framework import serializers, viewsets
from rest_framework.decorators import action, api_view
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from .models import *
import json

def role(u):
    if not u.is_authenticated: return 'none'
    if u.is_superuser: return 'owner'
    return next((r for r in ['owner','frontdesk','trainer','member'] if u.groups.filter(name=r).exists()),'none')

@ensure_csrf_cookie
def session(request):
    return JsonResponse({'authenticated':request.user.is_authenticated,'role':role(request.user) if request.user.is_authenticated and role(request.user)!='none' else None})

@csrf_protect
def signin(request):
    if request.method!='POST': return JsonResponse({},status=405)
    try: data=json.loads(request.body)
    except ValueError: return JsonResponse({'error':'Invalid JSON'},status=400)
    if not isinstance(data,dict) or not all(isinstance(data.get(k),str) for k in ("username","password")):
        return JsonResponse({"error":"Invalid credentials"},status=400)
    user=authenticate(request,username=data.get('username'),password=data.get('password'))
    if not user: return JsonResponse({'error':'Invalid credentials'},status=401)
    if role(user)=='none': return JsonResponse({'error':'Account has no application role'},status=403)
    from .protection import matching_counter
    from django.conf import settings
    if role(user) in ('owner','frontdesk','trainer'):
        with transaction.atomic():
            device=StaffMFA.objects.select_for_update().filter(user=user).first()
            if device:
                counter=matching_counter(device.secret,data.get('otp'))
                if counter is None or counter<=device.last_counter:
                    return JsonResponse({'error':'Valid unused authenticator code required'},status=401)
                device.last_counter=counter; device.save(update_fields=['last_counter'])
            elif settings.REQUIRE_STAFF_MFA:
                return JsonResponse({'error':'Staff MFA enrollment required'},status=403)
            login(request,user)
    else: login(request,user)
    return JsonResponse({'role':role(user)})

@csrf_protect
def signout(request):
    if request.method!='POST': return JsonResponse({},status=405)
    logout(request); return JsonResponse({'ok':True})

class Base(viewsets.ModelViewSet):
    http_method_names=['get','post','patch','head','options']
    readers=('owner','frontdesk')
    writers=('owner','frontdesk')
    def get_queryset(self):
        r=role(self.request.user)
        if r not in self.readers: raise PermissionDenied()
        qs=self.queryset.all()
        if r in ('trainer','member'):
            key='trainer' if r=='trainer' else 'user'
            prefix='' if self.queryset.model==Member else 'member__'
            qs=qs.filter(**{prefix+key:self.request.user})
        return qs
    def check_write(self):
        if role(self.request.user) not in self.writers: raise PermissionDenied()
    @transaction.atomic
    def perform_create(self,s):
        self.check_write(); obj=s.save(); Audit.objects.create(actor=self.request.user,action='create:'+obj._meta.model_name,object_id=str(obj.pk))
    @transaction.atomic
    def perform_update(self,s):
        self.check_write(); obj=s.save(); Audit.objects.create(actor=self.request.user,action='update:'+obj._meta.model_name,object_id=str(obj.pk))

def serializer(model,fields='__all__',readonly=()):
    meta=type('Meta',(),{'model':model,'fields':fields,'read_only_fields':readonly})
    labels={
        'member':'member.name','branch':'branch.name','plan':'plan.name','trainer':'trainer.username','user':'user.username',
        'training':'training.title','exercise':'exercise.name','item':'item.description','invoice':'invoice.subscription.member.name',
        'subscription':'subscription.member.name','received_by':'received_by.username','converted_member':'converted_member.name'}
    attrs={'Meta':meta}
    names={f.name for f in model._meta.fields}
    for key,source in labels.items():
        if key in names and (fields=='__all__' or key in fields):
            label=key+'_label'; attrs[label]=serializers.CharField(source=source,read_only=True,default='')
            if fields!='__all__': meta.fields=tuple(meta.fields)+(label,)
    return type(model.__name__+'Serializer',(serializers.ModelSerializer,),attrs)

class MemberView(Base):
    queryset=Member.objects.all(); serializer_class=serializer(Member,('id','branch','name','phone','joined','trainer','user','birthday'),('trainer','user'))
    readers=('owner','frontdesk','trainer','member')
    writers=('owner','frontdesk')
    def get_serializer_class(self):
        if role(self.request.user) != 'owner':
            return serializer(Member, ('id','branch','name','phone','joined','trainer','user','birthday'), ('trainer','user'))
        return self.serializer_class
class PlanSerializer(serializers.ModelSerializer):
    days=serializers.IntegerField(min_value=1,max_value=3650)
    price=serializers.DecimalField(max_digits=12,decimal_places=2,min_value=Decimal('0'))
    class Meta:
        model=Plan
        fields='__all__'

class PlanView(Base):
    queryset=Plan.objects.all(); serializer_class=PlanSerializer; writers=('owner',)
class FreezeInput(serializers.Serializer):
    start = serializers.DateField()
    end = serializers.DateField()
    reason = serializers.CharField(max_length=200)

class SubscriptionView(Base):
    queryset=Subscription.objects.all(); serializer_class=serializer(Subscription,readonly=('end','price','cancelled'))
    http_method_names=['get','post','head','options']
    @transaction.atomic
    def perform_create(self,s):
        self.check_write(); m=s.validated_data['member']; Member.objects.select_for_update().get(pk=m.pk)
        plan=s.validated_data['plan']; start=s.validated_data['start']; end=start+timedelta(days=plan.days-1)
        if not plan.active or plan.days<1 or plan.price<0: raise ValidationError('Invalid plan')
        if Subscription.objects.filter(member=m,cancelled=False,start__lte=end,end__gte=start).exists(): raise ValidationError('Overlapping subscription')
        obj=s.save(end=end,price=plan.price); Invoice.objects.create(subscription=obj,amount=plan.price,due=start)
        Audit.objects.create(actor=self.request.user,action='subscription:create',object_id=str(obj.pk))
    @action(detail=True, methods=['post'])
    @transaction.atomic
    def freeze(self, request, pk=None):
        self.check_write()
        obj = self.get_object()
        Member.objects.select_for_update().get(pk=obj.member_id)
        obj = Subscription.objects.select_for_update().get(pk=obj.pk)
        form = FreezeInput(data=request.data); form.is_valid(raise_exception=True)
        a,b = form.validated_data['start'],form.validated_data['end']
        if obj.cancelled or a < max(obj.start, timezone.localdate()) or b < a or b > obj.end:
            raise ValidationError('Freeze must be within remaining membership dates')
        if obj.freezes.filter(start__lte=b,end__gte=a).exists():
            raise ValidationError('Overlapping freeze')
        new_end = obj.end + timedelta(days=(b-a).days+1)
        if Subscription.objects.filter(member=obj.member,cancelled=False,start__lte=new_end,end__gte=obj.start).exclude(pk=obj.pk).exists():
            raise ValidationError('Extension conflicts with another subscription')
        Freeze.objects.create(subscription=obj,**form.validated_data)
        obj.end=new_end; obj.save(update_fields=['end'])
        Audit.objects.create(actor=request.user,action='subscription:freeze',object_id=str(obj.pk))
        return Response(self.get_serializer(obj).data)

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def cancel(self, request, pk=None):
        if role(request.user) != 'owner': raise PermissionDenied()
        obj=self.get_object()
        Member.objects.select_for_update().get(pk=obj.member_id)
        obj=Subscription.objects.select_for_update().get(pk=obj.pk)
        if not obj.cancelled:
            obj.cancelled=True; obj.save(update_fields=['cancelled'])
            Audit.objects.create(actor=request.user,action='subscription:cancel',object_id=str(obj.pk))
        return Response(self.get_serializer(obj).data)

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def renew(self, request, pk=None):
        self.check_write(); old=self.get_object()
        Member.objects.select_for_update().get(pk=old.member_id)
        latest=Subscription.objects.filter(member_id=old.member_id,cancelled=False).order_by('-end').first()
        start=max(timezone.localdate(),latest.end+timedelta(days=1)) if latest else timezone.localdate()
        form=self.get_serializer(data={'member':old.member_id,'plan':request.data.get('plan',old.plan_id),'start':start})
        form.is_valid(raise_exception=True); self.perform_create(form)
        return Response(form.data,status=201)

    @action(detail=True, methods=['post'])
    @transaction.atomic
    def installments(self, request, pk=None):
        self.check_write(); sub=self.get_object()
        Member.objects.select_for_update().get(pk=sub.member_id)
        invoices=list(Invoice.objects.select_for_update().filter(subscription=sub).order_by('pk'))
        if sub.cancelled or len(invoices)!=1 or Payment.objects.filter(invoice__in=invoices).exists():
            raise ValidationError('Only an unpaid, unsplit invoice can be split')
        class Item(serializers.Serializer):
            amount=serializers.DecimalField(max_digits=12,decimal_places=2,min_value=Decimal('0.01'))
            due=serializers.DateField()
        form=Item(data=request.data.get('items',[]),many=True); form.is_valid(raise_exception=True)
        items=form.validated_data
        if not 2<=len(items)<=12 or sum(x['amount'] for x in items)!=invoices[0].amount or any(x['due']<sub.start for x in items):
            raise ValidationError('Provide 2–12 installments totaling the invoice, due on or after start')
        invoices[0].amount=items[0]['amount']; invoices[0].due=items[0]['due']; invoices[0].save(update_fields=['amount','due'])
        Invoice.objects.bulk_create([Invoice(subscription=sub,**x) for x in items[1:]])
        Audit.objects.create(actor=request.user,action='invoice:split',object_id=str(sub.pk))
        return Response(serializer(Invoice)(Invoice.objects.filter(subscription=sub),many=True).data)

def net_paid(qs):
    return (qs.aggregate(v=Sum('amount'))['v'] or Decimal(0))-(Refund.objects.filter(payment__in=qs).aggregate(v=Sum('amount'))['v'] or Decimal(0))

class InvoiceSerializer(serializer(Invoice)):
    outstanding = serializers.SerializerMethodField()
    cancelled = serializers.BooleanField(source='subscription.cancelled', read_only=True)
    plan_label = serializers.CharField(source='subscription.plan.name', read_only=True)
    def get_outstanding(self, obj):
        return format(max(Decimal('0'), obj.amount-net_paid(Payment.objects.filter(invoice=obj))), '.2f')

class InvoiceView(Base):
    queryset=Invoice.objects.select_related('subscription__member','subscription__plan').order_by('due','pk'); serializer_class=InvoiceSerializer; http_method_names=['get','head','options']
class FeeRecordView(Base):
    readers=('owner','frontdesk','member')
    def get_queryset(self):
        r=role(self.request.user)
        if r=='member': return Payment.objects.filter(invoice__subscription__member__user=self.request.user)
        return super().get_queryset()
    queryset=Payment.objects.all(); serializer_class=serializer(Payment,readonly=('received_by',)); http_method_names=['get','post','head','options']
    @transaction.atomic
    def perform_create(self,s):
        self.check_write(); invoice=Invoice.objects.select_for_update().get(pk=s.validated_data['invoice'].pk)
        amount=s.validated_data['amount']; paid=net_paid(Payment.objects.filter(invoice=invoice))
        if invoice.subscription.cancelled: raise ValidationError('Membership is cancelled')
        if amount<=0 or paid+amount>invoice.amount: raise ValidationError('Invalid amount or overpayment')
        obj=s.save(received_by=self.request.user); Audit.objects.create(actor=self.request.user,action='fee:record',object_id=str(obj.pk))
    @transaction.atomic
    def create(self, request, *args, **kwargs):
        self.check_write()
        try: ref=UUID(str(request.data.get('reference')))
        except (ValueError,TypeError): raise ValidationError('Valid payment reference required')
        try: invoice=Invoice.objects.select_for_update().get(pk=request.data.get('invoice'))
        except (Invoice.DoesNotExist,ValueError,TypeError): raise ValidationError('Invalid invoice')
        old=Payment.objects.filter(reference=ref).first()
        if old:
            try: same_amount=old.amount==Decimal(str(request.data.get('amount')))
            except InvalidOperation: same_amount=False
            if old.invoice_id!=invoice.pk or old.mode!=request.data.get('mode') or not same_amount:
                raise ValidationError('Reference already used; inspect existing payment')
            return Response(self.get_serializer(old).data)
        try:
            with transaction.atomic():
                return super().create(request,*args,**kwargs)
        except IntegrityError:
            raise ValidationError("Conflicting payment reference; inspect existing payment before retrying")

    @action(detail=True,methods=['get'])
    def printable(self,request,pk=None):
        from django.utils.html import format_html
        p=self.get_object()
        html=format_html('<!doctype html><html lang="en"><meta charset="utf-8"><title>Membership fee receipt {}</title><h1>Gym membership fee receipt #{}</h1><p>Member: {}</p><p>Date: {}</p><p>Invoice: {}</p><p>Received (INR): {}</p><p>Mode: {}</p><p>Historical adjustment (INR): {}</p><p>Net received (INR): {}</p><p>Use your browser print menu to print or save as PDF.</p></html>',p.pk,p.pk,p.invoice.subscription.member.name,timezone.localtime(p.created),p.invoice_id,p.amount,p.mode,p.amount-net_paid(Payment.objects.filter(pk=p.pk)),net_paid(Payment.objects.filter(pk=p.pk)))
        return HttpResponse(html,content_type='text/html; charset=utf-8')

    @action(detail=True,methods=['get'])
    def receipt(self,request,pk=None):
        p=self.get_object()
        return HttpResponse(f'Receipt #{p.pk}\nDate: {p.created.isoformat()}\nInvoice: {p.invoice_id}\nAmount INR: {p.amount}\nMode: {p.mode}\nHistorical adjustment INR: {p.amount-net_paid(Payment.objects.filter(pk=p.pk))}\n',content_type='text/plain',headers={'Content-Disposition':f'attachment; filename="receipt-{p.pk}.txt"'})

def close_stale_visits(member, actor):
    today=timezone.localdate()
    for visit in Visit.objects.select_for_update().filter(member=member,check_out__isnull=True):
        if timezone.localtime(visit.check_in).date() < today:
            # Unknown departure: zero duration, explicitly audited, not a fabricated attendance duration.
            visit.check_out=visit.check_in
            visit.save(update_fields=['check_out'])
            Audit.objects.create(actor=actor,action='visit:auto_close_unknown',object_id=str(visit.pk))
    if Visit.objects.filter(member=member,check_out__isnull=True).exists(): raise ValidationError('Open visit exists today')

class VisitView(Base):
    queryset=Visit.objects.all(); serializer_class=serializer(Visit,readonly=('check_out',)); readers=('owner','frontdesk','trainer','member'); http_method_names=['get','post','head','options']
    @transaction.atomic
    def perform_create(self,s):
        self.check_write(); m=s.validated_data['member']; Member.objects.select_for_update().get(pk=m.pk)
        close_stale_visits(m,self.request.user)
        today=timezone.localdate()
        if not Subscription.objects.filter(member=m,cancelled=False,start__lte=today,end__gte=today).exclude(freezes__in=Freeze.objects.filter(start__lte=today,end__gte=today)).exists(): raise ValidationError('No active membership')
        super().perform_create(s)
    @action(detail=True,methods=['post'])
    @transaction.atomic
    def checkout(self,request,pk=None):
        self.check_write(); v=Visit.objects.select_for_update().get(pk=self.get_object().pk)
        if v.check_out is None:
            v.check_out=timezone.now(); v.save(update_fields=['check_out'])
            Audit.objects.create(actor=request.user,action="visit:checkout",object_id=str(v.pk))
        return Response(self.get_serializer(v).data)
class LeadView(Base):
    queryset=Lead.objects.all(); serializer_class=serializer(Lead,readonly=('converted_member',))
    @action(detail=True,methods=['post'])
    @transaction.atomic
    def convert(self,request,pk=None):
        self.check_write()
        lead=Lead.objects.select_for_update().get(pk=self.get_object().pk)
        if lead.converted_member_id: return Response({'member':lead.converted_member_id})
        form=serializers.IntegerField(min_value=1)
        branch=Branch.objects.filter(pk=form.run_validation(request.data.get('branch'))).first()
        if not branch: raise ValidationError('Unknown branch')
        if Member.objects.filter(phone=lead.phone).exists(): raise ValidationError('Phone already registered; review manually')
        from django.db import IntegrityError
        try:
            with transaction.atomic(): member=Member.objects.create(branch=branch,name=lead.name,phone=lead.phone)
        except IntegrityError: raise ValidationError('Phone already registered')
        lead.converted_member=member; lead.status='converted'; lead.save(update_fields=['converted_member','status'])
        Audit.objects.create(actor=request.user,action='lead:convert',object_id=str(lead.pk))
        return Response({'member':member.pk},status=201)
class ExpenseView(Base):
    queryset=Expense.objects.all(); serializer_class=serializer(Expense); readers=writers=('owner',)
    def perform_create(self,s):
        if s.validated_data['amount']<=0: raise ValidationError('Expense must be positive')
        super().perform_create(s)
    def perform_update(self,s):
        if s.validated_data.get('amount',s.instance.amount)<=0: raise ValidationError('Expense must be positive')
        super().perform_update(s)
class BranchView(Base):
    queryset=Branch.objects.all(); serializer_class=serializer(Branch); writers=('owner',)


@api_view(['GET'])
def dashboard(request):
    r=role(request.user)
    if r not in ('owner','frontdesk'): raise PermissionDenied()
    today=timezone.localdate(); month=today.replace(day=1)
    active=Subscription.objects.filter(cancelled=False,start__lte=today,end__gte=today).exclude(freezes__in=Freeze.objects.filter(start__lte=today,end__gte=today))
    total=lambda qs: qs.aggregate(v=Sum('amount'))['v'] or Decimal('0')
    outstanding=sum((max(Decimal('0'),i.amount-net_paid(Payment.objects.filter(invoice=i))) for i in Invoice.objects.filter(subscription__cancelled=False)),Decimal('0'))
    result={'members':Member.objects.count(),'active_members':active.values('member').distinct().count(),'visits_today':Visit.objects.filter(check_in__date=today).count(),'expiring_7_days':active.filter(end__lte=today+timedelta(days=7)).count(),'outstanding_total':outstanding,'collected_this_month':total(Payment.objects.filter(created__date__gte=month,created__date__lte=today))}
    result['collected_this_month']-=total(Refund.objects.filter(created__date__range=(month,today)))
    if r!='owner':
        for key in ('outstanding_total','collected_this_month','refunds_this_month'): result.pop(key,None)
    if r=='owner':
        result['expenses_this_month']=total(Expense.objects.filter(date__range=(month,today)))
        result['cash_surplus_this_month']=result['collected_this_month']-result['expenses_this_month']
    return Response(result)

@api_view(['GET'])
def financial_export(request):
    if role(request.user)!='owner': raise PermissionDenied()
    response=HttpResponse(content_type='text/csv',headers={'Content-Disposition':'attachment; filename="finance.csv"'})
    writer=csv.writer(response); writer.writerow(['invoice_id','subscription_id','due','billed_inr','net_paid_inr','outstanding_inr'])
    for i in Invoice.objects.order_by('pk').iterator():
        paid=net_paid(Payment.objects.filter(invoice=i)); writer.writerow([i.pk,i.subscription_id,i.due,i.amount,paid,0 if i.subscription.cancelled else max(Decimal('0'),i.amount-paid)])
    return response

# Training writes use scoped related objects, not just scoped list queries.
def scoped_member(user, member):
    r=role(user)
    if r=='owner' or (r=='trainer' and member.trainer_id==user.pk) or (r=='member' and member.user_id==user.pk): return
    raise PermissionDenied()

class ProgressView(Base):
    queryset=Progress.objects.all(); serializer_class=serializer(Progress); readers=writers=('owner','trainer','member')
    def validate_write(self,s):
        scoped_member(self.request.user,s.validated_data.get('member',getattr(s.instance,'member',None)))
        if s.validated_data.get('weight',1)<=0 or (s.validated_data.get('waist') is not None and s.validated_data['waist']<=0): raise ValidationError('Measurements must be positive')
    def perform_create(self,s): self.validate_write(s); super().perform_create(s)
    def perform_update(self,s):
        if 'member' in s.validated_data and s.validated_data['member'].pk != s.instance.member_id: raise ValidationError('Member cannot be changed')
        self.validate_write(s); super().perform_update(s)

class TrainingView(Base):
    queryset=Training.objects.all(); serializer_class=serializer(Training,readonly=('approved',)); readers=('owner','trainer','member'); writers=('owner','trainer')
    def get_queryset(self):
        qs=super().get_queryset()
        return qs.filter(approved=True) if role(self.request.user)=='member' else qs
    def perform_create(self,s):
        self.check_write(); scoped_member(self.request.user,s.validated_data['member']); super().perform_create(s)
    @transaction.atomic
    def perform_update(self,s):
        s.instance=Training.objects.select_for_update().get(pk=s.instance.pk)
        self.check_write(); scoped_member(self.request.user,s.instance.member)
        if 'member' in s.validated_data and s.validated_data['member'].pk != s.instance.member_id: raise ValidationError('Member cannot be changed')
        s.validated_data['approved']=False
        super().perform_update(s)

    @action(detail=True,methods=['post'])
    @transaction.atomic
    def approve(self,request,pk=None):
        if role(request.user)!='owner': raise PermissionDenied()
        obj=Training.objects.select_for_update().get(pk=self.get_object().pk)
        obj.approved=True; obj.save(update_fields=['approved'])
        Audit.objects.create(actor=request.user,action='approve:training',object_id=str(obj.pk))
        return Response(self.get_serializer(obj).data)

class ExerciseView(Base):
    http_method_names=['get','post','head','options']
    queryset=Exercise.objects.all(); serializer_class=serializer(Exercise); readers=('owner','trainer','member'); writers=('owner','trainer')
    def get_queryset(self):
        if role(self.request.user) not in self.readers: raise PermissionDenied()
        return self.queryset.all()

class TrainingItemView(Base):
    queryset=TrainingItem.objects.all(); serializer_class=serializer(TrainingItem); readers=('owner','trainer','member'); writers=('owner','trainer')
    def get_queryset(self):
        r=role(self.request.user); qs=self.queryset.all()
        if r=='owner': return qs
        if r=='trainer': return qs.filter(training__member__trainer=self.request.user)
        if r=='member': return qs.filter(training__member__user=self.request.user,training__approved=True)
        raise PermissionDenied()
    def validate_item(self,s):
        self.check_write(); t=s.validated_data.get('training',getattr(s.instance,'training',None)); scoped_member(self.request.user,t.member)
        for field,limit in [('day',7),('sets',100),('reps',1000)]:
            if not 1<=s.validated_data.get(field,getattr(s.instance,field,1))<=limit: raise ValidationError(f'Invalid {field}')
    def invalidate(self, plan):
        if plan.approved:
            plan.approved=False; plan.save(update_fields=['approved'])
            Audit.objects.create(actor=self.request.user,action='invalidate:training',object_id=str(plan.pk))
    @transaction.atomic
    def perform_create(self,s):
        plan=Training.objects.select_for_update().get(pk=s.validated_data['training'].pk)
        s.validated_data['training']=plan
        self.validate_item(s); super().perform_create(s); self.invalidate(plan)
    @transaction.atomic
    def perform_update(self,s):
        plan=Training.objects.select_for_update().get(pk=s.instance.training_id)
        s.instance=TrainingItem.objects.select_for_update().get(pk=s.instance.pk)
        if "training" in s.validated_data and s.validated_data["training"].pk != s.instance.training_id: raise ValidationError("Training cannot be changed")
        self.validate_item(s); super().perform_update(s); self.invalidate(plan)

class CompletionView(Base):
    queryset=Completion.objects.all(); serializer_class=serializer(Completion); readers=('owner','trainer','member'); writers=('member',); http_method_names=['get','post','head','options']
    def get_queryset(self):
        r=role(self.request.user); qs=self.queryset.all()
        if r=='owner': return qs
        if r=='trainer': return qs.filter(item__training__member__trainer=self.request.user)
        if r=='member': return qs.filter(item__training__member__user=self.request.user,item__training__approved=True)
        raise PermissionDenied()
    @transaction.atomic
    def perform_create(self,s):
        self.check_write(); plan=Training.objects.select_for_update().get(pk=s.validated_data['item'].training_id); item=TrainingItem.objects.select_for_update().get(pk=s.validated_data['item'].pk); scoped_member(self.request.user,plan.member)
        d=s.validated_data
        if not plan.approved or not 1<=d.get('set_number',1)<=item.sets or d.get('weight',0)<0 or d['date']>timezone.localdate(): raise ValidationError('Invalid completion')
        if Completion.objects.filter(item=item,date=d['date'],set_number=d.get('set_number',1)).exists(): raise ValidationError('Already recorded')
        super().perform_create(s)

class HealthConsentView(Base):
    queryset=HealthConsent.objects.all(); serializer_class=serializer(HealthConsent); readers=('owner','member'); writers=('member',); http_method_names=['get','post','head','options']
    def list(self,request,*args,**kwargs):
        response=super().list(request,*args,**kwargs)
        Audit.objects.create(actor=request.user,action='read:healthconsent:list',object_id='scoped')
        return response
    def retrieve(self,request,*args,**kwargs):
        response=super().retrieve(request,*args,**kwargs)
        Audit.objects.create(actor=request.user,action='read:healthconsent',object_id=str(kwargs['pk']))
        return response
    def perform_create(self,s):
        self.check_write(); scoped_member(self.request.user,s.validated_data['member']); super().perform_create(s)

class NotificationConsentView(Base):
    queryset=NotificationConsent.objects.all(); serializer_class=serializer(NotificationConsent); readers=('owner','member'); writers=('member',); http_method_names=['get','post','head','options']
    def perform_create(self,s):
        self.check_write(); scoped_member(self.request.user,s.validated_data['member']); super().perform_create(s)

class NotificationView(Base):
    queryset=Notification.objects.all(); serializer_class=serializer(Notification); readers=('owner',); writers=(); http_method_names=['get','head','options']

class TemplateItemSerializer(serializers.Serializer):
    day=serializers.IntegerField(min_value=1,max_value=7)
    description=serializers.CharField(max_length=200)
    sets=serializers.IntegerField(min_value=1,max_value=100,default=1)
    reps=serializers.IntegerField(min_value=1,max_value=1000,default=1)

class TemplateSerializer(serializers.ModelSerializer):
    items=TemplateItemSerializer(many=True)
    class Meta:
        model=TrainingTemplate
        fields='__all__'
        read_only_fields=('creator','approved')
    def validate_items(self,value):
        if not 1<=len(value)<=100: raise ValidationError('Provide 1–100 schedule items')
        return value

class TemplateView(Base):
    queryset=TrainingTemplate.objects.all()
    serializer_class=TemplateSerializer
    readers=writers=('owner','trainer')
    def get_queryset(self):
        r=role(self.request.user)
        if r=='owner': return self.queryset.all()
        if r=='trainer': return self.queryset.filter(Q(creator=self.request.user)|Q(approved=True))
        raise PermissionDenied()
    @transaction.atomic
    def perform_create(self,s):
        self.check_write(); obj=s.save(creator=self.request.user)
        Audit.objects.create(actor=self.request.user,action='create:template',object_id=str(obj.pk))
    @transaction.atomic
    def perform_update(self,s):
        self.check_write(); obj=TrainingTemplate.objects.select_for_update().get(pk=s.instance.pk)
        if role(self.request.user)!='owner' and obj.creator_id!=self.request.user.pk: raise PermissionDenied()
        s.instance=obj; s.save(approved=False)
        Audit.objects.create(actor=self.request.user,action='update:template',object_id=str(obj.pk))
    @action(detail=True,methods=['post'])
    @transaction.atomic
    def approve(self,request,pk=None):
        if role(request.user)!='owner': raise PermissionDenied()
        obj=TrainingTemplate.objects.select_for_update().get(pk=self.get_object().pk)
        obj.approved=True; obj.save(update_fields=['approved'])
        Audit.objects.create(actor=request.user,action='approve:template',object_id=str(obj.pk))
        return Response(self.get_serializer(obj).data)
    @action(detail=True,methods=['post'])
    @transaction.atomic
    def assign(self,request,pk=None):
        self.check_write(); obj=TrainingTemplate.objects.select_for_update().get(pk=self.get_object().pk)
        if not obj.approved: raise ValidationError('Template requires approval')
        ids=serializers.ListField(child=serializers.IntegerField(min_value=1),min_length=1,max_length=50).run_validation(request.data.get('members'))
        if len(set(ids))!=len(ids): raise ValidationError('Duplicate member')
        members=list(Member.objects.select_for_update().filter(pk__in=ids).order_by('pk'))
        if len(members)!=len(ids): raise ValidationError('Unknown member')
        for member in members: scoped_member(request.user,member)
        result=[]
        for member in members:
            plan=Training.objects.create(member=member,kind=obj.kind,title=obj.title,instructions=obj.instructions,approved=False)
            TrainingItem.objects.bulk_create([TrainingItem(training=plan,**item) for item in obj.items])
            Audit.objects.create(actor=request.user,action='assign:template',object_id=str(plan.pk)); result.append(plan.pk)
        return Response({'training_ids':result},status=201)

class RecurringExpenseSerializer(serializers.ModelSerializer):
    amount=serializers.DecimalField(max_digits=12,decimal_places=2,min_value=Decimal('0.01'))
    class Meta:
        model=RecurringExpense
        fields='__all__'

class RecurringExpenseView(Base):
    queryset=RecurringExpense.objects.all()
    serializer_class=RecurringExpenseSerializer
    readers=writers=('owner',)
