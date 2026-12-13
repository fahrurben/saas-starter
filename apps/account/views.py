import json
import logging
import os
from datetime import datetime, timezone

import rest_framework_simplejwt
import stripe
from django.contrib.auth.models import Group
from django.core.serializers.json import DjangoJSONEncoder
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_POST
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, generics, mixins, permissions, status
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter
from rest_framework.permissions import AllowAny, BasePermission, DjangoModelPermissions
from rest_framework.response import Response
from rest_framework.views import APIView, csrf_exempt, settings
from rest_framework.viewsets import GenericViewSet
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from apps.account.constant import SUCCESS_RESPONSE
from apps.account.models import CustomUser, UserProfile
from apps.account.services import (
    create_subscription,
    invite_user,
    register_company,
    verify_user,
)
from apps.common.mixins import (
    CustomDestroyModelMixin,
    CustomListModelMixin,
    CustomRetrieveModelMixin,
    CustomUpdateModelMixin,
)
from apps.company.models import Company, CompanySubscription

from .serializers import (
    CompanySubscriptionSerializer,
    CustomLoginSerializer,
    InviteSerializer,
    PermissionSerializer,
    RegisterSerializer,
    UpdateProfileSerializer,
    UserConfirmationSerializer,
    UserProfileSerializer,
    UserSerializer,
)


class CustomLoginView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        serializer = CustomLoginSerializer(data=request.data)

        if serializer.is_valid():
            user = serializer.validated_data["user"]
            profile = serializer.validated_data["profile"]
            company_id = serializer.validated_data["company_id"]

            # Fetch existing token or create a new one for the user
            refresh = RefreshToken.for_user(user)
            refresh["company_id"] = company_id

            user_profile_serializer = UserProfileSerializer(profile)

            # Return custom payload back to the client
            return Response(
                {
                    "refresh": str(refresh),
                    "access": str(refresh.access_token),
                    "user_profile": user_profile_serializer.data,
                },
                status=status.HTTP_200_OK,
            )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class CustomRefreshTokenView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        print(request.data)
        refreshToken = request.data.get("refreshToken")

        if refreshToken:
            try:
                refresh = RefreshToken(refreshToken)

                return Response(
                    {
                        "refresh": str(refresh),
                        "access": str(refresh.access_token),
                    },
                    status=status.HTTP_200_OK,
                )
            except TokenError:
                return Response(
                    {"message": "Invalid token"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        return Response(
            {"message": "Token not provided"}, status=status.HTTP_400_BAD_REQUEST
        )


class RegisterView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        serializer = RegisterSerializer(data=request.data)

        if serializer.is_valid(raise_exception=True):
            validated_data = serializer.validated_data
            register_company(
                email=validated_data.get("email"),
                password=validated_data.get("password"),
                first_name=validated_data.get("first_name"),
                last_name=validated_data.get("last_name"),
                company_name=validated_data.get("company_name"),
                birthday=validated_data.get("birthday"),
                gender=validated_data.get("gender"),
            )

            return Response(SUCCESS_RESPONSE)


class VerifiyUserView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        verification_code = request.GET.get("verification_code")

        user = CustomUser.objects.filter(
            is_verified=False, verification_code=verification_code
        ).first()

        if user:
            verification_status = verify_user(
                user=user, verification_code=verification_code
            )
            if verification_status:
                return Response(SUCCESS_RESPONSE)

        return Response(
            {"error": "Wrong confirmation code."}, status=status.HTTP_400_BAD_REQUEST
        )


class UserConfirmationView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        serializer = UserConfirmationSerializer(data=request.data)

        if serializer.is_valid(raise_exception=True):

            validated_data = serializer.validated_data
            email = validated_data.get("email")
            verification_code = validated_data.get("verification_code")
            password = validated_data.get("password")

            user = get_object_or_404(CustomUser, email=email)

            if user.verification_code == verification_code:
                user.set_password(password)
                user.is_verified = True
                user.save()
                return Response(SUCCESS_RESPONSE)

            return Response(
                {"error": "Wrong confirmation code."},
                status=status.HTTP_400_BAD_REQUEST,
            )


class CanChangeUser(BasePermission):
    def has_permission(self, request, view):
        return request.user and request.user.has_perm("account.change_customuser")


class ManageUserView(
    CustomListModelMixin,
    CustomRetrieveModelMixin,
    CustomDestroyModelMixin,
    GenericViewSet,
):
    queryset = CustomUser.objects.all()
    serializer_class = UserSerializer
    authentication_classes = [rest_framework_simplejwt.authentication.JWTAuthentication]
    permission_classes = [DjangoModelPermissions]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["email", "is_active", "is_verified"]
    ordering_fields = ["first_name", "id"]
    ordering = ["first_name", "id"]

    def get_queryset(self):
        company_id = self.request.auth.get("company_id")
        q = CustomUser.objects.filter(userprofile__company_id=company_id).order_by(
            "first_name", "id"
        )
        return q

    @action(detail=False, methods=["post"])
    def invite(self, request):
        company_id = self.request.auth.get("company_id")
        serializer = InviteSerializer(
            data=request.data, context={"company_id": company_id}
        )
        company = Company.objects.get(id=company_id)

        if serializer.is_valid(raise_exception=True):
            validated_data = serializer.validated_data

            invite_user(
                email=validated_data.get("email"),
                first_name=validated_data.get("first_name"),
                last_name=validated_data.get("first_name"),
                company=company,
                birthday=validated_data.get("birthday"),
                gender=validated_data.get("gender"),
            )

            return Response(SUCCESS_RESPONSE)

    @action(detail=True, methods=["post"], permission_classes=[CanChangeUser])
    def assign_permissions(self, request, pk):
        serializer = PermissionSerializer(data=request.data)

        if serializer.is_valid(raise_exception=True):
            validated_data = serializer.validated_data

            user = CustomUser.objects.get(pk=pk)
            print(validated_data.get("permissions", {}))
            for permission_name, val in validated_data.get("permissions", {}).items():
                permission_group = Group.objects.get(name=permission_name)
                if val:
                    user.groups.add(permission_group)
                else:
                    user.groups.remove(permission_group)

            return Response(SUCCESS_RESPONSE)


class UserProfileView(
    CustomListModelMixin,
    CustomRetrieveModelMixin,
    CustomUpdateModelMixin,
    GenericViewSet,
):
    queryset = UserProfile.objects.all()
    serializer_class = UserProfileSerializer
    authentication_classes = [rest_framework_simplejwt.authentication.JWTAuthentication]
    permission_classes = [DjangoModelPermissions]

    def get_queryset(self):
        company_id = self.request.auth.get("company_id")
        q = UserProfile.objects.filter(company_id=company_id).order_by(
            "user__first_name", "id"
        )
        return q

    def has_object_permission(self, request, view, obj):
        # Allow read-only methods (GET, HEAD, OPTIONS) only for the owner
        if request.method in ["put", "patch"]:
            return obj.user == request.user
        return False

    @action(detail=False, methods=["get"])
    def my_profile(self, request):
        company_id = self.request.auth.get("company_id")
        user_profile = UserProfile.objects.filter(company_id=company_id).first()

        if user_profile is None:
            return Response(
                {"error": "User profile not exist"},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = UserProfileSerializer(user_profile)

        return Response(
            serializer.data,
        )

    @action(detail=False, methods=["patch"])
    def update_profile(self, request):
        company_id = self.request.auth.get("company_id")
        user_profile = UserProfile.objects.filter(company_id=company_id).first()

        if user_profile is None:
            return Response(
                {"error": "User profile not exist"},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = UpdateProfileSerializer(data=request.data)

        if serializer.is_valid(raise_exception=True):
            validated_data = serializer.validated_data
            user = user_profile.user
            user.first_name = validated_data.get("first_name")
            user.last_name = validated_data.get("last_name")
            user.save()

            user_profile.birthday = validated_data.get("birthday")
            user_profile.gender = validated_data.get("gender")
            user_profile.save()

        return Response(SUCCESS_RESPONSE)


class CreateSubscriptionView(APIView):
    authentication_classes = [rest_framework_simplejwt.authentication.JWTAuthentication]

    def post(self, request, *args, **kwargs):
        company_id = self.request.auth.get("company_id")
        company = Company.objects.get(id=company_id)
        invoice_url = create_subscription(company=company)
        return Response({"invoice_url": invoice_url})


class GetSubscriptionView(APIView):
    authentication_classes = [rest_framework_simplejwt.authentication.JWTAuthentication]

    def get(self, request, *args, **kwargs):
        company_id = self.request.auth.get("company_id")
        company = Company.objects.get(id=company_id)
        company_subscription = (
            company.subscription if hasattr(company, "subscription") else None
        )

        if company_subscription:
            serializer = CompanySubscriptionSerializer(company_subscription)
            return Response(serializer.data)
        else:
            return Response({})


@csrf_exempt
@require_POST
def stripe_webhook(request):
    logger = logging.getLogger(__name__)
    payload = request.body
    sig_header = request.META.get("HTTP_STRIPE_SIGNATURE")

    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
        )
    except (ValueError, stripe.error.SignatureVerificationError):
        return HttpResponse(status=400)

    logger.info("Stripe %s: %s", event["type"], event["data"])

    # 1. Initial checkout completed
    if event["type"] == "checkout.session.completed":
        session_obj = event["data"]["object"]
        session = session_obj.to_dict()
        company_id = session.get("client_reference_id")
        logger.info("company_id %s", company_id)

        if company_id:
            company = Company.objects.get(id=int(company_id))
            subscription = stripe.Subscription.retrieve(session.get("subscription"))
            subscription_start_date = datetime.fromtimestamp(
                subscription.start_date, tz=timezone.utc
            )

            item = subscription["items"]["data"][0]
            current_period_start = datetime.fromtimestamp(
                item["current_period_start"], tz=timezone.utc
            )
            current_period_end = datetime.fromtimestamp(
                item["current_period_end"], tz=timezone.utc
            )

            company_sub = CompanySubscription.objects.update_or_create(
                company=company,
                defaults={
                    "stripe_customer_id": session.get("customer"),
                    "stripe_subscription_id": session.get("subscription"),
                    "subscription_start_date": subscription_start_date,
                    "current_period_start": current_period_start,
                    "current_period_end": current_period_end,
                    "subscription_status": "active",
                },
            )
            logger.info("company_sub %s", company_sub)

    # 2. Subscription status changes (renewals, cancellations, failed payments)
    elif event["type"] in [
        "customer.subscription.updated",
        "customer.subscription.deleted",
    ]:
        subscription_data = event["data"]["object"]
        CompanySubscription.objects.filter(
            stripe_subscription_id=subscription_data["id"]
        ).update(status=subscription_data["status"])

    return HttpResponse(status=200)
