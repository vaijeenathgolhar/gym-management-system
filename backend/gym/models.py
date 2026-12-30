from .protection import EncryptedTextField
from django.db import models
from django.conf import settings
class Branch(models.Model):
    name = models.CharField(max_length=120)

class Member(models.Model):
    branch = models.ForeignKey('Branch', on_delete=models.PROTECT)
    user = models.OneToOneField(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT)
    trainer = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, related_name='trainees', on_delete=models.PROTECT)
    name = models.CharField(max_length=120)
    phone = models.CharField(max_length=20, unique=True)
    joined = models.DateField(auto_now_add=True)
    birthday = models.DateField(null=True,blank=True)

class Plan(models.Model):
    name = models.CharField(max_length=100)
    days = models.PositiveIntegerField()
    price = models.DecimalField(max_digits=12, decimal_places=2)
    active = models.BooleanField(default=True)

class Subscription(models.Model):
    member = models.ForeignKey('Member', on_delete=models.PROTECT)
    plan = models.ForeignKey('Plan', on_delete=models.PROTECT)
    start = models.DateField()
    end = models.DateField()
    cancelled = models.BooleanField(default=False)
    price = models.DecimalField(max_digits=12, decimal_places=2)

class Invoice(models.Model):
    subscription = models.ForeignKey('Subscription', on_delete=models.PROTECT)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    due = models.DateField()

class Payment(models.Model):
    invoice = models.ForeignKey('Invoice', on_delete=models.PROTECT)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    mode = models.CharField(max_length=10, choices=[('cash','Cash'),('upi','UPI'),('card','Card')])
    reference = models.UUIDField(unique=True)
    received_by = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    created = models.DateTimeField(auto_now_add=True)

class Visit(models.Model):
    member = models.ForeignKey('Member',on_delete=models.PROTECT)
    check_in = models.DateTimeField(auto_now_add=True)
    check_out = models.DateTimeField(null=True,blank=True)

class Lead(models.Model):
    converted_member = models.ForeignKey(Member,null=True,blank=True,on_delete=models.PROTECT)
    name = models.CharField(max_length=120)
    phone = models.CharField(max_length=20)
    status = models.CharField(max_length=20,default='new')
    follow_up = models.DateField(null=True,blank=True)

class Expense(models.Model):
    category = models.CharField(max_length=80)
    amount = models.DecimalField(max_digits=12,decimal_places=2)
    date = models.DateField()
    note = models.TextField(blank=True)

class Progress(models.Model):
    member = models.ForeignKey('Member',on_delete=models.PROTECT)
    date = models.DateField()
    weight = models.DecimalField(max_digits=6,decimal_places=2)
    waist = models.DecimalField(max_digits=6,decimal_places=2,null=True,blank=True)

class Training(models.Model):
    member = models.ForeignKey('Member',on_delete=models.PROTECT)
    kind = models.CharField(max_length=10,choices=[('workout','Workout'),('diet','Diet')])
    title = models.CharField(max_length=120)
    instructions = models.TextField()
    approved = models.BooleanField(default=False)

class Audit(models.Model):
    actor = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    action = models.CharField(max_length=100)
    object_id = models.CharField(max_length=80)
    created = models.DateTimeField(auto_now_add=True)

class Freeze(models.Model):
    subscription = models.ForeignKey(Subscription, on_delete=models.PROTECT, related_name='freezes')
    start = models.DateField()
    end = models.DateField()
    reason = models.CharField(max_length=200)
    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(end__gte=models.F('start')), name='freeze_valid_dates')]

class Refund(models.Model):
    payment = models.ForeignKey(Payment, on_delete=models.PROTECT, related_name='refunds')
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    reference = models.UUIDField(unique=True)
    reason = models.CharField(max_length=200)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created = models.DateTimeField(auto_now_add=True)

class Exercise(models.Model):
    name = models.CharField(max_length=120, unique=True)
    muscle_group = models.CharField(max_length=80)
    instructions = models.TextField()

class TrainingItem(models.Model):
    training = models.ForeignKey(Training,on_delete=models.PROTECT,related_name='items')
    day = models.PositiveSmallIntegerField()
    exercise = models.ForeignKey(Exercise,null=True,blank=True,on_delete=models.PROTECT)
    description = models.CharField(max_length=200)
    sets = models.PositiveSmallIntegerField(default=1)
    reps = models.PositiveSmallIntegerField(default=1)

class Completion(models.Model):
    item = models.ForeignKey(TrainingItem,on_delete=models.PROTECT)
    date = models.DateField()
    set_number = models.PositiveSmallIntegerField(default=1)
    reps = models.PositiveSmallIntegerField(default=0)
    weight = models.DecimalField(max_digits=6,decimal_places=2,default=0)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['item','date','set_number'],name='unique_training_completion')]

class HealthConsent(models.Model):
    member = models.ForeignKey(Member,on_delete=models.PROTECT)
    conditions = EncryptedTextField(blank=True)
    injuries = EncryptedTextField(blank=True)
    allergies = EncryptedTextField(blank=True)
    consent = models.BooleanField()
    created = models.DateTimeField(auto_now_add=True)

class NotificationConsent(models.Model):
    member = models.ForeignKey(Member,on_delete=models.PROTECT)
    email = models.EmailField()
    opted_in = models.BooleanField()
    birthday_reminders = models.BooleanField(default=False)
    created = models.DateTimeField(auto_now_add=True)

class Notification(models.Model):
    member = models.ForeignKey(Member,on_delete=models.PROTECT)
    key = models.CharField(max_length=180,unique=True)
    subject = models.CharField(max_length=150)
    body = models.TextField()
    status = models.CharField(max_length=20,default='pending')
    attempts = models.PositiveIntegerField(default=0)
    next_attempt = models.DateTimeField()
    sent_at = models.DateTimeField(null=True,blank=True)

class TrainerAssignment(models.Model):
    member = models.ForeignKey(Member,on_delete=models.PROTECT)
    trainer = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name='assignment_history')
    actor = models.ForeignKey(settings.AUTH_USER_MODEL,null=True,on_delete=models.PROTECT,related_name='assignment_changes')
    started = models.DateTimeField()
    ended = models.DateTimeField(null=True,blank=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['member'],condition=models.Q(ended__isnull=True),name='one_current_trainer_assignment')]

class TrainingTemplate(models.Model):
    creator = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    title = models.CharField(max_length=120)
    kind = models.CharField(max_length=10,choices=[('workout','Workout'),('diet','Diet')])
    instructions = models.TextField()
    items = models.JSONField(default=list)
    approved = models.BooleanField(default=False)

class RecurringExpense(models.Model):
    category = models.CharField(max_length=80)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    start = models.DateField()
    active = models.BooleanField(default=True)
    note = models.TextField(blank=True)

class ExpenseOccurrence(models.Model):
    rule = models.ForeignKey(RecurringExpense, on_delete=models.PROTECT)
    period = models.DateField()
    expense = models.OneToOneField(Expense, on_delete=models.PROTECT)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['rule','period'], name='unique_expense_period')]

class StaffMFA(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL,on_delete=models.CASCADE)
    secret = EncryptedTextField()
    last_counter = models.BigIntegerField(default=-1)
