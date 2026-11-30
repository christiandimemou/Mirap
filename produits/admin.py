from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from modeltranslation.admin import TranslationAdmin

from core.admin_mixins import WorkflowAdminMixin

from .models import Price, ProducerProfile, Product, ProductCategory, Recipe


@admin.register(ProductCategory)
class ProductCategoryAdmin(TranslationAdmin):
    list_display = ("name", "order")
    list_editable = ("order",)


class PriceInline(admin.TabularInline):
    """Historique en lecture seule ; la saisie se fait dans « Prix » (circuit de validation)."""

    model = Price
    extra = 0
    fields = ("amount", "market_type", "city", "effective_date", "status")
    readonly_fields = fields
    can_delete = False
    show_change_link = True

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Product)
class ProductAdmin(TranslationAdmin):
    list_display = ("name", "packaging", "category", "is_local", "is_active", "order")
    list_filter = ("category", "is_local", "is_active")
    list_editable = ("order", "is_active")
    search_fields = ("name",)
    inlines = [PriceInline]
    fieldsets = (
        (None, {"fields": ("name", "category", "packaging", "image", "description", "is_active", "order")}),
        (_("Produit du terroir (P07)"), {"fields": ("is_local", "origin_region", "seasonality", "sales_points")}),
    )


@admin.register(Price)
class PriceAdmin(WorkflowAdminMixin, TranslationAdmin):
    list_display = ("product", "amount", "market_price", "market_type", "city", "effective_date")
    list_filter = ("market_type", "city", "product__category")
    search_fields = ("product__name",)
    autocomplete_fields = ("product",)
    date_hierarchy = "effective_date"
    save_as = True


@admin.register(ProducerProfile)
class ProducerProfileAdmin(WorkflowAdminMixin, TranslationAdmin):
    list_display = ("name", "region")
    filter_horizontal = ("products",)


@admin.register(Recipe)
class RecipeAdmin(WorkflowAdminMixin, TranslationAdmin):
    list_display = ("title",)
    filter_horizontal = ("products",)
