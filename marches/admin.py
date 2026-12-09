from django.contrib import admin
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from modeltranslation.admin import TranslationAdmin, TranslationTabularInline

from core.admin_mixins import WorkflowAdminMixin
from produits.models import Sale

from .models import City, Market, MarketPhoto, MarketType


@admin.register(City)
class CityAdmin(admin.ModelAdmin):
    list_display = ("name", "region")
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}


@admin.register(MarketType)
class MarketTypeAdmin(TranslationAdmin):
    list_display = ("name", "code", "color_badge", "order")
    list_editable = ("order",)
    prepopulated_fields = {"slug": ("name",)}

    @admin.display(description=_("Badge"))
    def color_badge(self, obj):
        return format_html(
            '<span style="background:{};color:#fff;padding:2px 8px;border-radius:4px">{}</span>', obj.color, obj.name
        )


class MarketPhotoInline(TranslationTabularInline):
    model = MarketPhoto
    extra = 1


class SaleInline(admin.TabularInline):
    """Ventes du marché : un produit par ligne (quantité de la journée)."""

    model = Sale
    extra = 1
    fields = ("date", "product", "quantity", "unit_price", "amount", "note")
    readonly_fields = ("amount",)
    autocomplete_fields = ("product",)
    verbose_name = _("vente")
    verbose_name_plural = _("ventes réalisées sur ce marché")
    classes = ("collapse",)


class StateFilter(admin.SimpleListFilter):
    title = _("statut automatique")
    parameter_name = "etat"

    def lookups(self, request, model_admin):
        return Market.State.choices

    def queryset(self, request, queryset):
        if self.value() == Market.State.UPCOMING:
            return queryset.upcoming()
        if self.value() == Market.State.ONGOING:
            return queryset.ongoing()
        if self.value() == Market.State.FINISHED:
            return queryset.finished()
        return queryset


@admin.register(Market)
class MarketAdmin(WorkflowAdminMixin, TranslationAdmin):
    list_display = ("title", "market_type", "city", "start_date", "end_date", "state_display")
    list_filter = (StateFilter, "market_type", "city")
    search_fields = ("title", "site", "district")
    date_hierarchy = "start_date"
    filter_horizontal = ("products",)
    autocomplete_fields = ("city",)
    inlines = [MarketPhotoInline, SaleInline]
    save_as = True  # « Enregistrer en tant que nouveau » : duplique un marché récurrent
    fieldsets = (
        (None, {"fields": ("title", "market_type", "is_featured")}),
        (_("Lieu"), {"fields": ("city", "district", "site", ("latitude", "longitude"), "access_info")}),
        (_("Dates et horaires"), {"fields": (("start_date", "end_date"), "recurrence", ("opening_time", "closing_time"), "hours_note")}),
        (_("Contenu"), {"fields": ("products", "description", "cover")}),
        (_("Validation"), {"fields": ("status", "review_comment", "created_by", "submitted_at", "validated_by", "published_at")}),
    )

    @admin.display(description=_("État"))
    def state_display(self, obj):
        return obj.state_label
