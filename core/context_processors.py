from .models import Alert, SiteSettings


def site_context(request):
    """Données présentes sur toutes les pages : paramètres, bandeau d'alerte (F01),
    types de marchés (menu et légendes)."""
    from marches.models import MarketType

    if request.path.startswith("/admin/"):
        return {}
    return {
        "site": SiteSettings.load(),
        "active_alert": Alert.objects.active().select_related("article").first(),
        "market_types": MarketType.objects.all(),
        "lite_mode": request.COOKIES.get("lite") == "1",
        # Cookies de mesure d'audience : uniquement avec l'accord du visiteur (P15)
        "analytics_consent": request.COOKIES.get("cookie_consent") == "analytics",
    }
