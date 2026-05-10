from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .api_views import SonicLogFileViewSet, SonicLogDataViewSet, InterpretationReportViewSet

router = DefaultRouter()
router.register(r'sonic-logs', SonicLogFileViewSet, basename='soniclogfile')
router.register(r'data-points', SonicLogDataViewSet, basename='sonilogdata')
router.register(r'interpretations', InterpretationReportViewSet, basename='interpretationreport')

urlpatterns = [
    path('', include(router.urls)),
]
