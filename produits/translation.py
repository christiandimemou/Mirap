from modeltranslation.translator import TranslationOptions, register

from .models import Price, ProducerProfile, Product, ProductCategory, Recipe


@register(ProductCategory)
class ProductCategoryTR(TranslationOptions):
    fields = ("name",)


@register(Product)
class ProductTR(TranslationOptions):
    fields = ("name", "packaging", "description", "seasonality", "sales_points")


@register(Price)
class PriceTR(TranslationOptions):
    fields = ("note",)


@register(ProducerProfile)
class ProducerProfileTR(TranslationOptions):
    fields = ("story",)


@register(Recipe)
class RecipeTR(TranslationOptions):
    fields = ("title", "ingredients", "steps")
