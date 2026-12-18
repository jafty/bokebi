from django.contrib import admin, messages
from django.utils import timezone
from django_otp.plugins.otp_totp.models import TOTPDevice

from domain.entities import HelpStatus
from domain.use_cases import MaintainHelpRequests
from surveys.forms import SITUATIONS

from .clock import SystemClock
from .models import HelpRequestRecord
from .repositories import DjangoHelpRepository, to_request


# Enrolment and key rotation are confined to the private console.
admin.site.unregister(TOTPDevice)


@admin.register(HelpRequestRecord)
class HelpRequestAdmin(admin.ModelAdmin):
    fields = (
        "email", "submitted_situations", "created_at", "review_date",
        "status", "contacted_at", "closed_at",
    )
    readonly_fields = fields
    list_display = ("email", "status", "created_at", "review_date")
    list_filter = ("status",)
    actions = ("mark_contacted", "mark_in_progress", "mark_closed")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        # Only the queue actions may modify a request.
        return obj is None and super().has_change_permission(request)

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.display(description="Situations transmises")
    def submitted_situations(self, obj):
        # Les anciens codes ne sont jamais proposés dans le formulaire actuel.
        historical = {"pay": "Évolution du poste ou du salaire", "health": "Charge et santé"}
        return " / ".join(
            SITUATIONS.get(code, historical.get(code, "Ancienne catégorie")) for code in obj.situations
        ) or "Aucune sélection"

    @admin.display(description="Revue interne", ordering="created_at")
    def review_date(self, obj):
        if obj.status != HelpStatus.NEW:
            return "—"
        review = to_request(obj).review_at
        if review <= timezone.now():
            return "À revoir"
        return timezone.localdate(review).strftime("%d/%m/%Y")

    def _advance(self, request, queryset, status):
        maintain = MaintainHelpRequests(DjangoHelpRepository(), SystemClock())
        invalid = 0
        for request_id in queryset.values_list("pk", flat=True):
            try:
                maintain.transition(request_id, status)
            except (ValueError, HelpRequestRecord.DoesNotExist):
                invalid += 1
        if invalid:
            self.message_user(request, f"{invalid} demande(s) sans changement de statut.", messages.WARNING)

    @admin.action(permissions=["change"], description="Marquer comme contacté")
    def mark_contacted(self, request, queryset):
        self._advance(request, queryset, HelpStatus.CONTACTED)

    @admin.action(permissions=["change"], description="Marquer comme en cours")
    def mark_in_progress(self, request, queryset):
        self._advance(request, queryset, HelpStatus.IN_PROGRESS)

    @admin.action(permissions=["change"], description="Clore les demandes")
    def mark_closed(self, request, queryset):
        self._advance(request, queryset, HelpStatus.CLOSED)
