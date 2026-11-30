from modeltranslation.translator import TranslationOptions, register

from .models import Partner, Tender, TenderDocument


@register(Partner)
class PartnerTR(TranslationOptions):
    fields = ("description",)


@register(Tender)
class TenderTR(TranslationOptions):
    fields = ("title", "description")


@register(TenderDocument)
class TenderDocumentTR(TranslationOptions):
    fields = ("title",)
