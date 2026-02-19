from rest_framework.routers import DefaultRouter
from django.urls import path, include

from .views import TaskViewSet
from .views import RegisterView, LoginView, LogoutView

router = DefaultRouter()
router.register(r"tasks", TaskViewSet, basename="task")

urlpatterns = [
    path("", include(router.urls)),
    path("auth/register/", RegisterView.as_view(), name="api-register"),
    path("auth/login/", LoginView.as_view(), name="api-login"),
    path("auth/logout/", LogoutView.as_view(), name="api-logout"),
]
