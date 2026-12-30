import base64, secrets, getpass
from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model
from django.contrib.sessions.models import Session
from django.db import transaction
from gym.models import StaffMFA, Audit
from gym.views import role
from gym.protection import matching_counter

class Command(BaseCommand):
    help='Enroll or replace staff authenticator interactively on a trusted terminal'
    def add_arguments(self,parser): parser.add_argument('username')
    def handle(self,*args,**options):
        user=get_user_model().objects.get(username=options['username'])
        if role(user) not in ('owner','frontdesk','trainer'): raise CommandError('Staff only')
        secret=base64.b32encode(secrets.token_bytes(20)).decode()
        self.stdout.write('Enter this secret into the authenticator (TOTP, SHA1, 6 digits, 30 seconds): '+secret)
        counter=matching_counter(secret,getpass.getpass('Authenticator code: '))
        if counter is None: raise CommandError('Verification failed; no change made')
        with transaction.atomic():
            StaffMFA.objects.update_or_create(user=user,defaults={'secret':secret,'last_counter':counter})
            for session in Session.objects.iterator():
                if session.get_decoded().get('_auth_user_id')==str(user.pk): session.delete()
            Audit.objects.create(actor=user,action='mfa:operator_enrollment',object_id=str(user.pk))
