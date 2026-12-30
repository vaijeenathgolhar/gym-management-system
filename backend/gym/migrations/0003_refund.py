from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [('gym','0002_freeze'), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [migrations.CreateModel(name='Refund', fields=[
        ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
        ('amount',models.DecimalField(max_digits=12,decimal_places=2)),
        ('reference',models.UUIDField(unique=True)),
        ('reason',models.CharField(max_length=200)),
        ('created',models.DateTimeField(auto_now_add=True)),
        ('actor',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,to=settings.AUTH_USER_MODEL)),
        ('payment',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name='refunds',to='gym.payment')),
    ])]
