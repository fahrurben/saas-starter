from django.urls import path
from rest_framework import routers

from .views import (
    CustomLoginView,
    CustomRefreshTokenView,
    RegisterView,
    UserConfirmationView,
    UserProfileView,
    VerifiyUserView,
    ManageUserView,
)

router = routers.SimpleRouter(trailing_slash=False)
router.register(r"users", ManageUserView)
router.register(r"profiles", UserProfileView)

urlpatterns = [
    path("login", CustomLoginView.as_view(), name="login"),
    path("refresh-token", CustomRefreshTokenView.as_view(), name="refresh-token"),
    path("register", RegisterView.as_view(), name="register"),
    path("verify-user", VerifiyUserView.as_view(), name="verify-user"),
    path("confirm-user", UserConfirmationView.as_view(), name="confirm-user"),
] + router.urls
