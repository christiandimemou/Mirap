"""Plan du site XML pour le référencement (9.2)."""
from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from actualites.models import Article
from marches.models import Market, MarketType
from partenaires.models import Partner
from produits.models import ProducerProfile, Product


class StaticSitemap(Sitemap):
    i18n = True
    changefreq = "weekly"
    priority = 0.8

    def items(self):
        return [
            "core:home", "core:institution", "core:presentation", "core:missions", "core:governance",
            "core:director_word", "core:faq", "core:contact", "marches:index", "marches:calendar",
            "marches:map", "produits:list", "produits:terroir", "partenaires:index",
            "partenaires:directory", "partenaires:conditions", "partenaires:tenders",
            "actualites:list", "actualites:communiques", "actualites:documents", "actualites:factchecks",
        ]

    def location(self, item):
        return reverse(item)


class MarketTypeSitemap(Sitemap):
    i18n = True

    def items(self):
        return MarketType.objects.all()


class MarketSitemap(Sitemap):
    i18n = True
    changefreq = "daily"

    def items(self):
        return Market.objects.published().current_and_upcoming()

    def lastmod(self, obj):
        return obj.updated_at


class ProductSitemap(Sitemap):
    i18n = True

    def items(self):
        return Product.objects.filter(is_active=True)

    def lastmod(self, obj):
        return obj.updated_at


class ArticleSitemap(Sitemap):
    i18n = True

    def items(self):
        return Article.objects.published()

    def lastmod(self, obj):
        return obj.updated_at


class PortraitSitemap(Sitemap):
    i18n = True

    def items(self):
        return ProducerProfile.objects.published()

    def lastmod(self, obj):
        return obj.updated_at


class PartnerSitemap(Sitemap):
    i18n = True

    def items(self):
        return Partner.directory()

    def lastmod(self, obj):
        return obj.updated_at


sitemaps = {
    "partenaires": PartnerSitemap,
    "portraits": PortraitSitemap,
    "static": StaticSitemap,
    "types": MarketTypeSitemap,
    "marches": MarketSitemap,
    "produits": ProductSitemap,
    "actualites": ArticleSitemap,
}
