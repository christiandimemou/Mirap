from django.urls import path
from django.utils.translation import gettext_lazy as _

from . import views

app_name = "actualites"

urlpatterns = [
    path("", views.article_list, name="list"),
    path(_("communiques/"), views.communiques, name="communiques"),
    path(_("documents/"), views.documents, name="documents"),
    path(_("vrai-ou-faux/"), views.fact_checks, name="factchecks"),
    path(_("mediatheque/"), views.mediatheque, name="mediatheque"),
    path(_("mediatheque/<slug:slug>/"), views.album_detail, name="album"),
    path("<slug:slug>/", views.article_detail, name="detail"),
]
