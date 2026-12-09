from django.contrib import admin
from django.contrib.admin.models import LogEntry
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from modeltranslation.admin import TranslationAdmin

from .admin_mixins import WorkflowAdminMixin
from .models import FAQ, Alert, ContactMessage, GovernanceMember, KeyFigure, Mission, Office, Page, SiteSettings
from .notifications import notify_validators

admin.site.site_header = _("Administration MIRAP")
admin.site.site_title = _("MIRAP Admin")
admin.site.index_title = _("Gestion du site institutionnel")


@admin.register(SiteSettings)
class SiteSettingsAdmin(TranslationAdmin):
    fieldsets = (
        (_("Identité"), {"fields": ("site_name", "tagline", "meta_description")}),
        (_("Coordonnées"), {"fields": ("address", "phone", "email", "opening_hours", "latitude", "longitude")}),
        (_("Réseaux sociaux"), {"fields": ("facebook_url", "youtube_url", "whatsapp_channel_url")}),
        (_("Statistiques (F05)"), {"fields": ("analytics_code",)}),
    )

    def has_add_permission(self, request):
        return not SiteSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Office)
class OfficeAdmin(TranslationAdmin):
    list_display = ("name", "city", "phone", "is_headquarters", "order")
    list_editable = ("order",)


@admin.register(Alert)
class AlertAdmin(TranslationAdmin):
    """F01 — publication immédiate ; le validateur est informé (7.1)."""

    list_display = ("message", "level", "is_active", "start_at", "end_at", "is_currently_visible")
    list_filter = ("level", "is_active")
    list_editable = ("is_active",)
    autocomplete_fields = ("article",)
    actions = ["deactivate"]

    @admin.display(boolean=True, description=_("Affichée"))
    def is_currently_visible(self, obj):
        return Alert.objects.active().filter(pk=obj.pk).exists()

    @admin.action(description=_("Désactiver les alertes sélectionnées"))
    def deactivate(self, request, queryset):
        queryset.update(is_active=False, end_at=timezone.now())

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)
        if obj.is_active:
            notify_validators(
                "Alerte publiée sur le site",
                f"{request.user} a publié une alerte (niveau : {obj.get_level_display()}) :\n\n"
                f"« {obj.message} »\n\nElle est visible immédiatement en tête de toutes les pages.",
            )


@admin.register(KeyFigure)
class KeyFigureAdmin(TranslationAdmin):
    """Chiffres clés : valeur saisie à la main ou calculée à partir des ventes / marchés."""

    list_display = ("label", "source", "period", "value", "shown_value", "order", "is_visible")
    list_editable = ("order", "is_visible")
    list_filter = ("source", "is_visible")
    readonly_fields = ("shown_value",)
    fieldsets = (
        (None, {"fields": ("label", "unit", "order", "is_visible")}),
        (_("Valeur"), {
            "fields": ("source", "period", "value", "shown_value"),
            "description": _("Choisissez « Saisie manuelle » et indiquez la valeur, ou une source automatique : "
                             "le chiffre se met alors à jour seul (toutes les 10 minutes). "
                             "Une valeur saisie remplace toujours le calcul."),
        }),
    )

    @admin.display(description=_("Affiché sur le site"))
    def shown_value(self, obj):
        if not obj.pk:
            return "—"
        suffix = f" {obj.unit}" if obj.unit else ""
        origin = _("calculé") if obj.is_automatic else _("saisi")
        return f"{obj.display_value}{suffix} ({origin})"


@admin.register(Page)
class PageAdmin(WorkflowAdminMixin, TranslationAdmin):
    list_display = ("title", "kind", "slug", "updated_at")
    list_filter = ("kind",)
    search_fields = ("title", "body")
    prepopulated_fields = {"slug": ("title",)}


@admin.register(Mission)
class MissionAdmin(TranslationAdmin):
    list_display = ("title", "order")
    list_editable = ("order",)


@admin.register(GovernanceMember)
class GovernanceMemberAdmin(TranslationAdmin):
    list_display = ("name", "position", "since", "order")
    list_editable = ("order",)


@admin.register(FAQ)
class FAQAdmin(WorkflowAdminMixin, TranslationAdmin):
    list_display = ("question", "theme", "order")
    list_filter = ("theme",)
    search_fields = ("question", "answer")


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ("created_at", "subject", "name", "email", "report_city", "state")
    list_filter = ("subject", "state", "created_at")
    search_fields = ("name", "email", "message", "report_product")
    list_editable = ("state",)
    readonly_fields = (
        "subject", "name", "email", "phone", "message", "report_product", "report_city",
        "report_place", "report_date", "report_photo", "consent", "created_at",
    )
    fields = readonly_fields + ("state", "internal_notes")

    def has_add_permission(self, request):
        return False


@admin.register(LogEntry)
class LogEntryAdmin(admin.ModelAdmin):
    """Journal des modifications : auteur, date et nature (7.2)."""

    list_display = ("action_time", "user", "content_type", "object_repr", "action_flag", "change_message")
    list_filter = ("action_flag", "content_type", "user")
    search_fields = ("object_repr", "change_message")
    date_hierarchy = "action_time"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
