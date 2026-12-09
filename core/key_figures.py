"""Calcul automatique des chiffres clés (F07) à partir des ventes, marchés et partenaires.
Les valeurs sont mises en cache 10 minutes pour ne pas recalculer à chaque visite."""

from datetime import date

from django.core.cache import cache
from django.utils import timezone
from django.utils.formats import number_format
from django.utils.translation import gettext as _

CACHE_SECONDS = 600


def period_bounds(period):
    today = timezone.localdate()
    if period == "annee":
        return date(today.year, 1, 1), today
    if period == "annee-1":
        return date(today.year - 1, 1, 1), date(today.year - 1, 12, 31)
    if period == "12m":
        index = today.year * 12 + today.month - 1 - 11
        return date(index // 12, index % 12 + 1, 1), today
    return None, None  # depuis le début


def period_year(period):
    today = timezone.localdate()
    return today.year - 1 if period == "annee-1" else today.year


def compute(source, period):
    """Valeur brute (nombre) d'un chiffre clé automatique."""
    from decimal import Decimal

    from django.db.models import DecimalField, ExpressionWrapper, F, Sum
    from django.db.models.functions import Coalesce

    from marches.models import Market
    from partenaires.models import Partner
    from produits.models import Sale

    start, end = period_bounds(period)

    def in_period(qs, field):
        if start:
            qs = qs.filter(**{f"{field}__gte": start, f"{field}__lte": end})
        return qs

    if source.startswith("ventes_"):
        sales = in_period(Sale.objects.all(), "date")
        if source == "ventes_tonnes":
            kg = sales.aggregate(v=Sum(ExpressionWrapper(
                F("quantity") * Coalesce(F("product__weight_kg"), Decimal("0")),
                output_field=DecimalField(max_digits=18, decimal_places=4))))["v"]
            return float(kg or 0) / 1000
        if source == "ventes_quantite":
            return float(sales.aggregate(v=Sum("quantity"))["v"] or 0)
        if source == "ventes_montant":
            return float(sales.aggregate(v=Sum("amount"))["v"] or 0)
        if source == "ventes_points":
            return sales.exclude(market__isnull=True).values("market").distinct().count()
    markets = in_period(Market.objects.published(), "start_date")
    if source == "marches_organises":
        return markets.exclude(end_date__isnull=True).count()  # hors magasins-témoins permanents
    if source == "villes_couvertes":
        return markets.values("city").distinct().count()
    if source == "partenaires":
        return Partner.directory().count()
    return 0


def format_number(value, source):
    """Affichage compact et lisible : 1 284 · 12,5 M · 3,4 Md."""
    billions, millions = _("Md"), _("M")  # abréviations traduites (Md → bn en anglais)
    if value >= 1_000_000_000:
        return number_format(value / 1_000_000_000, decimal_pos=1) + " " + billions
    if value >= 1_000_000:
        return number_format(value / 1_000_000, decimal_pos=1) + " " + millions
    decimals = 1 if source == "ventes_tonnes" and value < 100 else 0
    return number_format(value, decimal_pos=decimals, force_grouping=True)


def cached_value(figure):
    key = f"keyfigure:{figure.pk}:{figure.source}:{figure.period}:{figure.updated_marker}"
    value = cache.get(key)
    if value is None:
        value = compute(figure.source, figure.period)
        cache.set(key, value, CACHE_SECONDS)
    return value
