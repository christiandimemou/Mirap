from django.urls import path
from django.utils.translation import gettext_lazy as _

from . import views

app_name = "produits"

urlpatterns = [
    path("", views.price_list, name="list"),
    path(_("terroir/"), views.terroir, name="terroir"),
    path(_("recettes/<slug:slug>/"), views.recipe_detail, name="recipe"),
    path("<slug:slug>/", views.product_detail, name="detail"),
]
