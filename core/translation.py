"""F02 — Champs traduits FR / EN (django-modeltranslation)."""
from modeltranslation.translator import TranslationOptions, register

from .models import FAQ, Alert, GovernanceMember, KeyFigure, Mission, Office, Page, SiteSettings


@register(SiteSettings)
class SiteSettingsTR(TranslationOptions):
    fields = ("tagline", "address", "opening_hours", "meta_description")


@register(Office)
class OfficeTR(TranslationOptions):
    fields = ("name", "opening_hours")


@register(Alert)
class AlertTR(TranslationOptions):
    fields = ("message",)


@register(KeyFigure)
class KeyFigureTR(TranslationOptions):
    fields = ("label", "unit")


@register(Page)
class PageTR(TranslationOptions):
    fields = ("title", "intro", "body", "meta_description")


@register(Mission)
class MissionTR(TranslationOptions):
    fields = ("title", "description")


@register(GovernanceMember)
class GovernanceMemberTR(TranslationOptions):
    fields = ("position", "bio")


@register(FAQ)
class FAQTR(TranslationOptions):
    fields = ("question", "answer")
