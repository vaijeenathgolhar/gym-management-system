from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [('gym', '0001_initial')]
    operations = [migrations.CreateModel(name='Freeze', fields=[
        ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
        ('start', models.DateField()), ('end', models.DateField()), ('reason', models.CharField(max_length=200)),
        ('subscription', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='freezes', to='gym.subscription')),
    ], options={'constraints':[models.CheckConstraint(condition=models.Q(end__gte=models.F('start')), name='freeze_valid_dates')]})]
