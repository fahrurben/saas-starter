from datetime import timezone
from typing import ClassVar

from django.db import models

from apps.common.models import BaseModel


class Company(BaseModel):
    name = models.CharField(max_length=100, unique=True)
    subdomain = models.SlugField(max_length=150, unique=True)
    billing_email = models.EmailField(null=True)

    objects: ClassVar[models.Manager["Company"]] = models.Manager()


class SubscriptionPlan(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    interval = models.CharField(
        max_length=20,
        choices=[
            ("monthly", "Monthly"),
            ("yearly", "Yearly"),
        ],
        default="monthly",
    )
    features = models.JSONField(default=list)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Subscription Plan"
        verbose_name_plural = "Subscription Plans"

    def __str__(self):
        return f"{self.name} ({self.get_interval_display()})"


class CompanySubscription(models.Model):
    company = models.OneToOneField(
        Company, on_delete=models.CASCADE, related_name="subscription"
    )
    subscription_plan = models.ForeignKey(
        SubscriptionPlan,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="subscribers",
    )
    subscription_status = models.CharField(
        max_length=20,
        choices=[
            ("active", "Active"),
            ("inactive", "Inactive"),
            ("cancelled", "Cancelled"),
            ("trial", "Trial"),
        ],
        default="inactive",
    )
    subscription_start_date = models.DateTimeField(null=True, blank=True)
    subscription_end_date = models.DateTimeField(null=True, blank=True)
    current_period_start = models.DateTimeField(null=True, blank=True)
    current_period_end = models.DateTimeField(null=True, blank=True)
    trial_end_date = models.DateTimeField(null=True, blank=True)
    stripe_customer_id = models.CharField(max_length=255)
    stripe_subscription_id = models.CharField(max_length=255, blank=True, default="")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Company Subscription"
        verbose_name_plural = "Company Subscription"

    def __str__(self):
        return f"Subscription for {self.company.name}"

    @property
    def is_subscription_active(self):
        if self.subscription_status != "active":
            return False
        if self.subscription_end_date and self.subscription_end_date < timezone.now():
            return False
        return True

    @property
    def is_trial_active(self):
        if self.subscription_status != "trial":
            return False
        if self.trial_end_date and self.trial_end_date < timezone.now():
            return False
        return True
