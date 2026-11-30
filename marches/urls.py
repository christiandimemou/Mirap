from django.urls import path
from django.utils.translation import gettext_lazy as _

from . import views

app_name = "marches"

urlpatterns = [
    path("", views.market_index, name="index"),
    path(_("calendrier/"), views.calendar_view, name="calendar"),
    path(_("carte/"), views.map_view, name="map"),
    path("api/evenements.json", views.events_api, name="events_api"),
    path(_("type/<slug:slug>/"), views.market_type_list, name="type"),
    path("<slug:slug>/", views.market_detail, name="detail"),
    path("<slug:slug>/agenda.ics", views.market_ics, name="ics"),
    path("<slug:slug>/qr.svg", views.market_qr, name="qr"),
]
