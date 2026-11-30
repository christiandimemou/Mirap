from modeltranslation.translator import TranslationOptions, register

from .models import Album, Article, FactCheck, OfficialDocument, Photo, Video


@register(Article)
class ArticleTR(TranslationOptions):
    fields = ("title", "summary", "body", "image_alt")


@register(OfficialDocument)
class OfficialDocumentTR(TranslationOptions):
    fields = ("title", "description")


@register(Album)
class AlbumTR(TranslationOptions):
    fields = ("title", "description")


@register(Photo)
class PhotoTR(TranslationOptions):
    fields = ("caption",)


@register(Video)
class VideoTR(TranslationOptions):
    fields = ("title",)


@register(FactCheck)
class FactCheckTR(TranslationOptions):
    fields = ("claim", "explanation")
