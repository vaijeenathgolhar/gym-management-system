from django.db import migrations, models
from django.conf import settings
from django.utils import timezone
import django.db.models.deletion as deletion

def baseline(apps, schema_editor):
    Member=apps.get_model('gym','Member'); Assignment=apps.get_model('gym','TrainerAssignment')
    db=schema_editor.connection.alias
    Assignment.objects.using(db).bulk_create([Assignment(member_id=m.pk,trainer_id=m.trainer_id,started=timezone.now()) for m in Member.objects.using(db).exclude(trainer_id=None).iterator()])

class Migration(migrations.Migration):
    dependencies=[('gym','0005_operations'),migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[migrations.CreateModel(name='TrainerAssignment',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('started',models.DateTimeField()),('ended',models.DateTimeField(blank=True,null=True)),('member',models.ForeignKey(on_delete=deletion.PROTECT,to='gym.member')),('trainer',models.ForeignKey(on_delete=deletion.PROTECT,related_name='assignment_history',to=settings.AUTH_USER_MODEL)),('actor',models.ForeignKey(null=True,on_delete=deletion.PROTECT,related_name='assignment_changes',to=settings.AUTH_USER_MODEL))]),migrations.AddConstraint(model_name='trainerassignment',constraint=models.UniqueConstraint(fields=['member'],condition=models.Q(ended__isnull=True),name='one_current_trainer_assignment')),migrations.RunPython(baseline,migrations.RunPython.noop)]
