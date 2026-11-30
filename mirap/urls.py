from django.conf import settings
from django.conf.urls.i18n import i18n_patterns
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path
from django.utils.translation import gettext_lazy as _

from core.sitemaps import sitemaps
from core.views import robots_txt

urlpatterns = [
    path("admin/", admin.site.urls),
    path("i18n/", include("django.conf.urls.i18n")),  # sélecteur FR / EN (F02)
    path("sitemap.xml", sitemap, {"sitemaps": sitemaps}, name="django.contrib.sitemaps.views.sitemap"),
    path("robots.txt", robots_txt),
]

# Pages publiques préfixées par la langue : /fr/… et /en/…
urlpatterns += i18n_patterns(
    path(_("marches/"), include("marches.urls")),
    path(_("prix/"), include("produits.urls")),
    path(_("partenaires/"), include("partenaires.urls")),
    path(_("actualites/"), include("actualites.urls")),
    path("", include("core.urls")),  # en dernier : contient le motif générique des pages légales
    prefix_default_language=True,
)

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
