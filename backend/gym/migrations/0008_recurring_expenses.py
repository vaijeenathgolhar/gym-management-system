from django.db import migrations, models
import django.db.models.deletion as deletion

class Migration(migrations.Migration):
    dependencies=[('gym','0007_training_template')]
    operations=[
        migrations.CreateModel(name='RecurringExpense',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('category',models.CharField(max_length=80)),('amount',models.DecimalField(max_digits=12,decimal_places=2)),('start',models.DateField()),('active',models.BooleanField(default=True)),('note',models.TextField(blank=True))]),
        migrations.CreateModel(name='ExpenseOccurrence',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('period',models.DateField()),('rule',models.ForeignKey(on_delete=deletion.PROTECT,to='gym.recurringexpense')),('expense',models.OneToOneField(on_delete=deletion.PROTECT,to='gym.expense'))]),
        migrations.AddConstraint(model_name='expenseoccurrence',constraint=models.UniqueConstraint(fields=['rule','period'],name='unique_expense_period')),
        migrations.AddField(model_name='member',name='birthday',field=models.DateField(null=True,blank=True)),
        migrations.AddField(model_name='notificationconsent',name='birthday_reminders',field=models.BooleanField(default=False)),
    ]
