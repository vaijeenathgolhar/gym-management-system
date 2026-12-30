from django.db import migrations, models
from django.conf import settings
import django.db.models.deletion
import gym.protection

def encrypt_existing(apps, schema_editor):
    model=apps.get_model('gym','HealthConsent')
    db=schema_editor.connection.alias
    for row in model.objects.using(db).iterator():
        values={f:gym.protection.cipher().encrypt(getattr(row,f).encode()).decode() for f in ('conditions','injuries','allergies') if getattr(row,f)}
        if values: model.objects.using(db).filter(pk=row.pk).update(**values)

class Migration(migrations.Migration):
    dependencies=[('gym','0008_recurring_expenses'),migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[migrations.RunPython(encrypt_existing), *[migrations.AlterField(model_name='healthconsent',name=f,field=gym.protection.EncryptedTextField(blank=True)) for f in ('conditions','injuries','allergies')], migrations.CreateModel(name='StaffMFA',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('secret',gym.protection.EncryptedTextField()),('last_counter',models.BigIntegerField(default=-1)),('user',models.OneToOneField(on_delete=django.db.models.deletion.CASCADE,to=settings.AUTH_USER_MODEL))])]
