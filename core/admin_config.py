"""Configuration de l'administration : remplace le site par défaut par celui de la MIRAP."""

from django.contrib.admin.apps import AdminConfig


class MirapAdminConfig(AdminConfig):
    """Site d'administration MIRAP (tableau de bord, menu ordonné) : voir core/admin_site.py."""

    default_site = "core.admin_site.MirapAdminSite"
