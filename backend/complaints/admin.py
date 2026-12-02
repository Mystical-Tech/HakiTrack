from django.contrib import admin

from .models import ActivityLog, Complaint


class ActivityInline(admin.TabularInline):
    model = ActivityLog
    extra = 0
    can_delete = False
    readonly_fields = ["actor", "action", "created_at"]

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display = ["reference", "subject", "status", "complainant", "investigator"]
    list_filter = ["status"]
    inlines = [ActivityInline]

    # Changes happen in HakiTrack, where they are checked and logged.
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
