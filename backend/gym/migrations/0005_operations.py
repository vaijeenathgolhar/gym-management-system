from django.db import migrations, models
import django.db.models.deletion as deletion
class Migration(migrations.Migration):
    dependencies=[('gym','0004_training_details')]
    operations=[
        migrations.AddField(model_name='lead',name='converted_member',field=models.ForeignKey(null=True,blank=True,on_delete=deletion.PROTECT,to='gym.member')),
        migrations.CreateModel(name='NotificationConsent',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('email',models.EmailField(max_length=254)),('opted_in',models.BooleanField()),('created',models.DateTimeField(auto_now_add=True)),('member',models.ForeignKey(on_delete=deletion.PROTECT,to='gym.member'))]),
        migrations.CreateModel(name='Notification',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('key',models.CharField(max_length=180,unique=True)),('subject',models.CharField(max_length=150)),('body',models.TextField()),('status',models.CharField(default='pending',max_length=20)),('attempts',models.PositiveIntegerField(default=0)),('next_attempt',models.DateTimeField()),('sent_at',models.DateTimeField(blank=True,null=True)),('member',models.ForeignKey(on_delete=deletion.PROTECT,to='gym.member'))]),
    ]
