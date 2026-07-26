from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        (
            "CRM Information",
            {
                "fields": (
                    "role",
                    "manager",
                    "organization",
                    "team",
                    "phone",
                    "avatar",
                    "is_active_employee",
                )
            },
        ),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        (
            "CRM Information",
            {
                "fields": (
                    "email",
                    "role",
                    "manager",
                    "organization",
                    "team",
                    "phone",
                    "is_active_employee",
                )
            },
        ),
    )

    list_display = (
        "username",
        "email",
        "role",
        "manager",
        "is_active",
    )

    list_filter = (
        "role",
        "is_active",
        "is_staff",
    )