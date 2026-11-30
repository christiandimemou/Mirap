from django.contrib import admin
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
    list_display = ("title", "category", "year")
    list_filter = ("category", "year")
    search_fields = ("title",)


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
