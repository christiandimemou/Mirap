from modeltranslation.translator import TranslationOptions, register

from .models import Market, MarketPhoto, MarketType


@register(MarketType)
class MarketTypeTR(TranslationOptions):
    fields = ("name", "description", "opening_info")


@register(Market)
class MarketTR(TranslationOptions):
    fields = ("title", "description", "access_info", "hours_note", "recurrence")


@register(MarketPhoto)
class MarketPhotoTR(TranslationOptions):
    fields = ("caption",)
