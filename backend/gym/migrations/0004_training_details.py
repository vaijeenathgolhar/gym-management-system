from django.db import migrations, models
import django.db.models.deletion as deletion

class Migration(migrations.Migration):
    dependencies = [('gym','0003_refund')]
    operations = [
        migrations.CreateModel(name='Exercise',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('name',models.CharField(max_length=120,unique=True)),('muscle_group',models.CharField(max_length=80)),('instructions',models.TextField())]),
        migrations.CreateModel(name='TrainingItem',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('day',models.PositiveSmallIntegerField()),('description',models.CharField(max_length=200)),('sets',models.PositiveSmallIntegerField(default=1)),('reps',models.PositiveSmallIntegerField(default=1)),('exercise',models.ForeignKey(blank=True,null=True,on_delete=deletion.PROTECT,to='gym.exercise')),('training',models.ForeignKey(on_delete=deletion.PROTECT,related_name='items',to='gym.training'))]),
        migrations.CreateModel(name='Completion',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('date',models.DateField()),('set_number',models.PositiveSmallIntegerField(default=1)),('reps',models.PositiveSmallIntegerField(default=0)),('weight',models.DecimalField(max_digits=6,decimal_places=2,default=0)),('item',models.ForeignKey(on_delete=deletion.PROTECT,to='gym.trainingitem'))],options={'constraints':[models.UniqueConstraint(fields=('item','date','set_number'),name='unique_training_completion')]}),
        migrations.CreateModel(name='HealthConsent',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('conditions',models.TextField(blank=True)),('injuries',models.TextField(blank=True)),('allergies',models.TextField(blank=True)),('consent',models.BooleanField()),('created',models.DateTimeField(auto_now_add=True)),('member',models.ForeignKey(on_delete=deletion.PROTECT,to='gym.member'))]),
    ]
