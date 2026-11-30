from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class ActualitesConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "actualites"
    verbose_name = _("Actualités et médias")
