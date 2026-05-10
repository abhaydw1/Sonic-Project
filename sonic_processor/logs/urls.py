from django.urls import path
from . import views

app_name = 'logs'

urlpatterns = [
    path('', views.home, name='home'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('upload/', views.upload_sonic_log, name='upload'),
    path('log/<int:pk>/', views.log_detail, name='log_detail'),
    path('log/<int:pk>/multitrack/', views.multitrack_log_view, name='multitrack'),
    path('log/<int:pk>/visualize/', views.visualize_log, name='visualize'),
    path('log/<int:pk>/analysis/', views.analysis_report, name='analysis_report'),
    path('log/<int:pk>/quality/', views.quality_control, name='quality_control'),
    path('log/<int:pk>/delete/', views.delete_log, name='delete'),
]
