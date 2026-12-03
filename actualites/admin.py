from django.contrib import admin
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from modeltranslation.admin import TranslationAdmin, TranslationTabularInline

from core.admin_mixins import WorkflowAdminMixin
from core.models import Publishable
from core.notifications import notify_validators

from .models import Album, Article, FactCheck, OfficialDocument, Photo, Video


@admin.register(Article)
class ArticleAdmin(WorkflowAdminMixin, TranslationAdmin):
    list_display = ("title", "kind", "category", "date", "is_urgent")
    list_filter = ("kind", "category", "is_urgent")
    search_fields = ("title", "body")
    date_hierarchy = "date"

    def save_model(self, request, obj, form, change):
        # Urgence (7.2) : un communiqué urgent est publié le jour même,
        # le validateur en est informé immédiatement.
        urgent_publish = (
            obj.is_urgent
            and obj.kind == Article.Kind.RELEASE
            and obj.status != Publishable.Status.PUBLISHED
        )
        if urgent_publish:
            obj.approve(request.user)
        super().save_model(request, obj, form, change)
        if urgent_publish:
            notify_validators(
                "Communiqué urgent publié",
                f"{request.user} a publié en urgence le communiqué « {obj.title} ».",
            )


@admin.register(OfficialDocument)
class OfficialDocumentAdmin(WorkflowAdminMixin, TranslationAdmin):
    """P12 — Dépôt des documents officiels (PDF) : texte de création, plaquette,
    communiqués, rapports d'activité (après accord de la tutelle)."""

    list_display = ("title", "category", "year", "file_link", "file_size")
    list_filter = ("category", "year")
    search_fields = ("title", "description")
    fieldsets = (
        (_("Document"), {"fields": ("title", "category", "year", "file", "description")}),
        (_("Validation"), {
            "fields": ("status", "review_comment", "created_by", "submitted_at", "validated_by", "published_at"),
            "description": _("Le document apparaît sur la page « Documents officiels » du site une fois publié."),
        }),
    )

    @admin.display(description=_("Fichier"))
    def file_link(self, obj):
        if not obj.file:
            return "—"
        return format_html('<a href="{}" target="_blank" rel="noopener">{}</a>', obj.file.url, _("Ouvrir le PDF"))

    @admin.display(description=_("Taille"))
    def file_size(self, obj):
        return obj.size_label or "—"


class PhotoInline(TranslationTabularInline):
    model = Photo
    extra = 3


@admin.register(Album)
class AlbumAdmin(WorkflowAdminMixin, TranslationAdmin):
    list_display = ("title", "date")
    inlines = [PhotoInline]
    autocomplete_fields = ("market",)


@admin.register(Video)
class VideoAdmin(WorkflowAdminMixin, TranslationAdmin):
    list_display = ("title", "date")


@admin.register(FactCheck)
class FactCheckAdmin(WorkflowAdminMixin, TranslationAdmin):
    list_display = ("claim", "verdict", "verified_at")
    list_filter = ("verdict",)
    search_fields = ("claim", "explanation")
    autocomplete_fields = ("article",)
