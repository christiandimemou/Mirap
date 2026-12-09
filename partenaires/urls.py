from django.urls import path
from django.utils.translation import gettext_lazy as _

from . import views

app_name = "partenaires"

urlpatterns = [
    path("", views.partners_home, name="index"),
    path(_("annuaire/"), views.directory, name="directory"),
    path(_("annuaire/<slug:slug>/"), views.partner_detail, name="partner_detail"),
    path(_("devenir-partenaire/"), views.conditions, name="conditions"),
    path(_("devenir-partenaire/inscription/"), views.apply, name="apply"),
    path(_("devenir-partenaire/merci/"), views.apply_done, name="apply_done"),
    path(_("portraits/"), views.portraits, name="portraits"),
    path(_("portraits/<slug:slug>/"), views.portrait_detail, name="portrait"),
    path(_("appels-d-offres/"), views.tender_list, name="tenders"),
    path(_("appels-d-offres/<slug:slug>/"), views.tender_detail, name="tender_detail"),
]
