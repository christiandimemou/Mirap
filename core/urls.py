from django.urls import path
from django.utils.translation import gettext_lazy as _

from . import views

app_name = "core"

urlpatterns = [
    path("", views.home, name="home"),
    # P02 — La MIRAP
    path(_("la-mirap/"), views.institution, name="institution"),
    path(_("la-mirap/presentation/"), views.presentation, name="presentation"),
    path(_("la-mirap/missions/"), views.missions, name="missions"),
    path(_("la-mirap/gouvernance/"), views.governance, name="governance"),
    path(_("la-mirap/mot-de-l-administrateur/"), views.director_word, name="director_word"),
    # P13 / P14
    path(_("questions-frequentes/"), views.faq, name="faq"),
    path(_("contact/"), views.contact, name="contact"),
    path(_("contact/merci/"), views.contact_done, name="contact_done"),
    # F06
    path(_("recherche/"), views.search, name="search"),
    # P15
    path(_("plan-du-site/"), views.sitemap_page, name="sitemap"),
    path(_("version-legere/"), views.toggle_lite, name="lite"),
    path(_("preferences-cookies/"), views.cookie_preferences, name="cookie_preferences"),
    path("<slug:slug>/", views.legal_page, name="legal"),
]
