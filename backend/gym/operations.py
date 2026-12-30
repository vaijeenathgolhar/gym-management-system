from django.core import signing
from uuid import uuid4
from django.db import transaction
from django.utils import timezone
from django.http import HttpResponse
from rest_framework.decorators import api_view
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from .views import role, serializer, net_paid, close_stale_visits
from .models import Member, Visit, Subscription, Freeze, Audit, Training, Progress, Payment, Refund, Expense
from django.db.models import Sum
import csv

@api_view(['POST'])
def attendance_token(request):
    if role(request.user) != 'member': raise PermissionDenied()
    member=Member.objects.filter(user=request.user).first()
    if not member: raise PermissionDenied()
    return Response({'token':signing.dumps({'member':member.pk,'user':request.user.pk,'nonce':uuid4().hex},salt='gym-attendance-v1'),'expires_in':60})

@api_view(['POST'])
@transaction.atomic
def attendance_redeem(request):
    if role(request.user) not in ('owner','frontdesk'): raise PermissionDenied()
    try:
        token=request.data.get('token','')
        if not isinstance(token,str) or len(token)>2048: raise ValueError('Invalid token')
        payload=signing.loads(token,salt='gym-attendance-v1',max_age=60)
        member=Member.objects.select_for_update().get(pk=payload['member'],user_id=payload['user'])
    except (signing.BadSignature,Member.DoesNotExist,TypeError,KeyError,ValueError):
        raise ValidationError('Invalid or expired attendance token')
    today=timezone.localdate()
    if not Subscription.objects.filter(member=member,cancelled=False,start__lte=today,end__gte=today).exclude(freezes__in=Freeze.objects.filter(start__lte=today,end__gte=today)).exists(): raise ValidationError('No active membership')
    import hashlib
    digest=hashlib.sha256(request.data['token'].encode()).hexdigest()
    if Audit.objects.filter(action='attendance:token',object_id=digest).exists(): raise ValidationError('Token already used')
    close_stale_visits(member,request.user)
    visit=Visit.objects.create(member=member)
    Audit.objects.create(actor=request.user,action='attendance:token',object_id=digest)
    return Response(serializer(Visit)(visit).data,status=201)

@api_view(['GET'])
def workspace(request):
    r=role(request.user)
    if r not in ('trainer','member'): raise PermissionDenied()
    members=Member.objects.filter(**({'trainer':request.user} if r=='trainer' else {'user':request.user}))
    plans=Training.objects.filter(member__in=members)
    if r=='member': plans=plans.filter(approved=True)
    return Response({'members':members.count(),'workout_plans':plans.filter(kind='workout').count(),'diet_plans':plans.filter(kind='diet').count(),'visits_today':Visit.objects.filter(member__in=members,check_in__date=timezone.localdate()).count()})

@api_view(['GET'])
def member_export(request):
    r=role(request.user)
    if r not in ('owner','member'): raise PermissionDenied()
    members=Member.objects.all() if r=='owner' else Member.objects.filter(user=request.user)
    response=HttpResponse(content_type='text/csv',headers={'Content-Disposition':'attachment; filename="members.csv"'})
    writer=csv.writer(response); writer.writerow(['id','name','phone','joined'])
    def safe(v):
        v=str(v); return "'"+v if v.lstrip().startswith(('=','+','-','@')) or v.startswith(('\t','\r','\n')) else v
    for m in members.iterator(): writer.writerow([m.pk,safe(m.name),safe(m.phone),m.joined])
    return response

@api_view(['GET','POST'])
@transaction.atomic
def trainer_assignment(request):
    from django.contrib.auth import get_user_model
    from .models import TrainerAssignment
    from rest_framework import serializers
    if role(request.user) != 'owner': raise PermissionDenied()
    User=get_user_model()
    if request.method=='GET':
        return Response({'trainers':list(User.objects.filter(groups__name='trainer',is_active=True).distinct().values('id','username')),'history':list(TrainerAssignment.objects.order_by('-started').values('id','member_id','trainer_id','actor_id','started','ended'))})
    class Input(serializers.Serializer):
        member=serializers.IntegerField(min_value=1)
        trainer=serializers.IntegerField(min_value=1,allow_null=True)
    form=Input(data=request.data); form.is_valid(raise_exception=True)
    data=form.validated_data
    member=Member.objects.select_for_update().filter(pk=data['member']).first()
    if not member: raise ValidationError('Unknown member')
    trainer=data['trainer']
    if trainer is not None:
        user=User.objects.filter(pk=trainer,is_active=True).first()
        if not user or role(user)!='trainer': raise ValidationError('Select an active trainer')
    if member.trainer_id==trainer: return Response({'changed':False})
    now=timezone.now()
    TrainerAssignment.objects.filter(member=member,ended__isnull=True).update(ended=now)
    if trainer is not None: TrainerAssignment.objects.create(member=member,trainer_id=trainer,actor=request.user,started=now)
    member.trainer_id=trainer; member.save(update_fields=['trainer'])
    Audit.objects.create(actor=request.user,action='trainer:assignment',object_id=str(member.pk))
    return Response({'changed':True})

@api_view(['GET','POST'])
@transaction.atomic
def accounts(request):
    from django.contrib.auth import get_user_model
    from django.contrib.auth.models import Group
    from django.contrib.auth.password_validation import validate_password
    from django.core.exceptions import ValidationError as DjangoValidationError
    from rest_framework import serializers
    if role(request.user)!='owner': raise PermissionDenied()
    User=get_user_model()
    if request.method=='GET':
        return Response([{'id':u.pk,'username':u.username,'role':role(u)} for u in User.objects.all()])
    class Input(serializers.Serializer):
        username=serializers.CharField(max_length=150)
        password=serializers.CharField(max_length=128,trim_whitespace=False,write_only=True)
        role=serializers.ChoiceField(choices=['frontdesk','trainer','member'])
        member=serializers.IntegerField(required=False)
    f=Input(data=request.data); f.is_valid(raise_exception=True); d=f.validated_data
    member=None
    if d['role']=='member':
        member=Member.objects.select_for_update().filter(pk=d.get('member'),user__isnull=True).first()
        if not member: raise ValidationError('Select an existing member without a login')
    u=User(username=d['username'])
    try:
        u.full_clean(exclude=['password']); validate_password(d['password'],u)
    except DjangoValidationError as e: raise ValidationError(e.messages)
    u.set_password(d['password'])
    from django.db import IntegrityError
    try:
        with transaction.atomic(): u.save()
    except IntegrityError: raise ValidationError('Username already exists')
    u.groups.add(Group.objects.get_or_create(name=d['role'])[0])
    if member: member.user=u; member.save(update_fields=['user'])
    Audit.objects.create(actor=request.user,action='account:create',object_id=str(u.pk))
    return Response({'id':u.pk,'username':u.username,'role':d['role']},status=201)
