from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class AccUserAdmin(UserAdmin):
    list_display = ["username", "email", "role", "is_active"]
    list_filter = ["role", "is_active"]
    fieldsets = UserAdmin.fieldsets + (("Commission", {"fields": ["role", "phone"]}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("Commission", {"fields": ["email", "role", "phone"]}),)
