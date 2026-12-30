from django.db import migrations, models
from django.conf import settings
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies=[('gym','0006_trainer_assignment'),migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[migrations.CreateModel(name='TrainingTemplate',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('title',models.CharField(max_length=120)),('kind',models.CharField(max_length=10,choices=[('workout','Workout'),('diet','Diet')])),('instructions',models.TextField()),('items',models.JSONField(default=list)),('approved',models.BooleanField(default=False)),('creator',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,to=settings.AUTH_USER_MODEL))])]
