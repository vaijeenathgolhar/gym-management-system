from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from gym.models import HealthConsent, StaffMFA
from gym.protection import cipher

class Command(BaseCommand):
    help = 'Re-encrypt protected fields using the first configured key; stop application writers first.'
    def add_arguments(self, parser):
        parser.add_argument('--confirm-maintenance', action='store_true')
    def handle(self, *args, **options):
        if not options['confirm_maintenance']:
            raise CommandError('Stop application writers, back up database and keys, then confirm maintenance.')
        cipher()
        with transaction.atomic():
            for model, fields in [(HealthConsent, ['conditions','injuries','allergies']), (StaffMFA, ['secret'])]:
                count = 0
                for obj in model.objects.select_for_update().order_by('pk').iterator():
                    obj.save(update_fields=fields)
                    count += 1
                self.stdout.write(f'{model.__name__}: {count} rows re-encrypted')
