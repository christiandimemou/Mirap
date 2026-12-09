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
        (None, {"fields": ("name", "category", "packaging", "weight_kg", "image", "description", "is_active", "order")}),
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
    """Portrait d'un partenaire (producteur, coopérative, opérateur) affiché sur le site."""

    list_display = ("name", "region", "partner")
    list_filter = ("region",)
    search_fields = ("name", "story")
    filter_horizontal = ("products",)
    autocomplete_fields = ("partner",)
    fieldsets = (
        (_("Portrait"), {"fields": ("name", "partner", "region", "photo", "story", "products")}),
        (_("Validation"), {"fields": ("status", "review_comment", "created_by", "submitted_at", "validated_by", "published_at")}),
    )


@admin.register(Recipe)
class RecipeAdmin(WorkflowAdminMixin, TranslationAdmin):
    list_display = ("title",)
    filter_horizontal = ("products",)


# ---------------------------------------------------------------------------
# Ventes et statistiques
# ---------------------------------------------------------------------------
from django.urls import path  # noqa: E402

from .admin_views import product_stats, sales_dashboard  # noqa: E402
from .models import Sale  # noqa: E402


@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    """Saisie des ventes (aussi possible depuis la fiche d'un marché) + tableau de bord."""

    change_list_template = "admin/produits/sale/change_list.html"
    list_display = ("date", "product", "market", "city", "quantity", "unit_price", "amount")
    list_filter = ("product__category", "market_type", "city", "product")
    search_fields = ("product__name", "market__title", "note")
    date_hierarchy = "date"
    autocomplete_fields = ("product", "market")
    readonly_fields = ("amount", "created_by")
    fields = ("date", "product", "market", "city", "market_type", "quantity", "unit_price", "amount", "note", "created_by")
    list_per_page = 50

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)

    def get_urls(self):
        extra = [
            path("statistiques/", self.admin_site.admin_view(lambda r: sales_dashboard(r, self)), name="produits_sale_stats"),
            path("statistiques/produit/<int:pk>/", self.admin_site.admin_view(lambda r, pk: product_stats(r, self, pk)),
                 name="produits_sale_stats_product"),
        ]
        return extra + super().get_urls()
