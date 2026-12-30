from django.urls import path,include
from rest_framework.routers import DefaultRouter
from gym.views import *
router=DefaultRouter()
for name,view in [('notification-consents',NotificationConsentView),('notifications',NotificationView),('members',MemberView),('branches',BranchView),('plans',PlanView),('subscriptions',SubscriptionView),('invoices',InvoiceView),('fee-records',FeeRecordView),('visits',VisitView),('leads',LeadView),('expenses',ExpenseView),('progress',ProgressView),('training',TrainingView),('exercises',ExerciseView),('training-items',TrainingItemView),('completions',CompletionView),('health-consents',HealthConsentView)]: router.register(name,view)
router.register("templates",TemplateView)
router.register("recurring-expenses",RecurringExpenseView)
urlpatterns=[path('api/reports/finance/',financial_export),path('api/dashboard/',dashboard),path('api/session/',session),path('api/login/',signin),path('api/logout/',signout),path('api/',include(router.urls))]
from gym.operations import attendance_token, attendance_redeem, workspace, member_export
urlpatterns += [path('api/attendance-token/',attendance_token),path('api/attendance-redeem/',attendance_redeem),path('api/workspace/',workspace),path('api/reports/members/',member_export)]
from gym.operations import trainer_assignment
urlpatterns += [path('api/trainer-assignment/',trainer_assignment)]
from gym.operations import accounts
urlpatterns += [path('api/accounts/',accounts)]
