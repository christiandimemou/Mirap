"""
Statistiques des ventes : évolution par semaine / mois / année, produits les plus vendus,
détail d'une période ou d'un produit. Toutes les vues partagent les mêmes filtres.
"""

import calendar
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal
from urllib.parse import urlencode

from django.db.models import Count, DecimalField, ExpressionWrapper, F, Sum
from django.db.models.functions import Coalesce, TruncMonth, TruncWeek, TruncYear
from django.utils import formats, timezone
from django.utils.translation import gettext_lazy as _

from marches.models import City, MarketType

from .models import Product, ProductCategory, Sale

GRAINS = {
    "semaine": (_("Semaine"), TruncWeek),
    "mois": (_("Mois"), TruncMonth),
    "annee": (_("Année"), TruncYear),
}
METRICS = {
    "quantite": {"label": _("Quantité vendue"), "unit": _("unités"), "short": _("Quantité")},
    "montant": {"label": _("Chiffre d'affaires"), "unit": "FCFA", "short": _("Chiffre d'affaires")},
    "tonnage": {"label": _("Tonnage vendu"), "unit": _("tonnes"), "short": _("Tonnage")},
}
PERIODS = [
    ("3m", _("3 derniers mois")),
    ("12m", _("12 derniers mois")),
    ("annee", _("Cette année")),
    ("annee-1", _("Année dernière")),
    ("tout", _("Toute la période")),
    ("perso", _("Période personnalisée")),
]
MAX_COMPARED = 4  # palette catégorielle validée : 4 séries maximum sur un même graphique


def _parse_date(value):
    try:
        return date.fromisoformat(value) if value else None
    except ValueError:
        return None


def _first_of_month(d, back=0):
    index = d.year * 12 + d.month - 1 - back
    return date(index // 12, index % 12 + 1, 1)


@dataclass
class StatsFilter:
    grain: str = "mois"
    metric: str = "quantite"
    period: str = "12m"
    start: date = None
    end: date = None
    city: str = ""
    market_type: str = ""
    category: str = ""
    products: list = field(default_factory=list)
    detail: date = None

    @classmethod
    def from_request(cls, request):
        g = request.GET
        f = cls(
            grain=g.get("grain") if g.get("grain") in GRAINS else "mois",
            metric=g.get("indicateur") if g.get("indicateur") in METRICS else "quantite",
            period=g.get("periode") if g.get("periode") in dict(PERIODS) else "12m",
            city=g.get("ville", ""),
            market_type=g.get("type", ""),
            category=g.get("categorie", ""),
            detail=_parse_date(g.get("detail")),
        )
        f.products = [int(p) for p in g.getlist("produits") if p.isdigit()][:MAX_COMPARED]
        today = timezone.localdate()
        if f.period == "3m":
            f.start, f.end = _first_of_month(today, 2), today
        elif f.period == "annee":
            f.start, f.end = date(today.year, 1, 1), today
        elif f.period == "annee-1":
            f.start, f.end = date(today.year - 1, 1, 1), date(today.year - 1, 12, 31)
        elif f.period == "tout":
            first = Sale.objects.order_by("date").values_list("date", flat=True).first()
            f.start, f.end = (first or today), today
        elif f.period == "perso":
            f.start = _parse_date(g.get("du")) or _first_of_month(today, 11)
            f.end = _parse_date(g.get("au")) or today
        else:  # 12 derniers mois
            f.start, f.end = _first_of_month(today, 11), today
        if f.start > f.end:
            f.start, f.end = f.end, f.start
        if f.grain == "semaine" and f.period != "perso":
            f.start = bucket_start(f.start, "semaine")  # première semaine complète (commence un lundi)
        return f

    # --- Paramètres d'URL (liens cliquables qui conservent les filtres) ----
    def params(self, **override):
        data = {
            "grain": self.grain, "indicateur": self.metric, "periode": self.period,
            "ville": self.city, "type": self.market_type, "categorie": self.category,
        }
        if self.period == "perso":
            data.update(du=self.start.isoformat(), au=self.end.isoformat())
        data.update(override)
        items = [(k, v) for k, v in data.items() if v not in ("", None)]
        items += [("produits", p) for p in (override.get("produits_list") or self.products)]
        return urlencode([(k, v) for k, v in items if k != "produits_list"])

    @property
    def metric_info(self):
        return METRICS[self.metric]

    @property
    def grain_label(self):
        return GRAINS[self.grain][0]


# ---------------------------------------------------------------------------
# Agrégation
# ---------------------------------------------------------------------------
def base_queryset(f, product=None, start=None, end=None):
    qs = Sale.objects.filter(date__gte=start or f.start, date__lte=end or f.end)
    if f.city:
        qs = qs.filter(city__slug=f.city)
    if f.market_type:
        qs = qs.filter(market_type__slug=f.market_type)
    if f.category:
        qs = qs.filter(product__category__slug=f.category)
    if product is not None:
        qs = qs.filter(product=product)
    return qs


def metric_expression(metric):
    if metric == "montant":
        return Coalesce(Sum("amount"), 0)
    if metric == "tonnage":
        kg = ExpressionWrapper(F("quantity") * Coalesce(F("product__weight_kg"), Decimal("0")),
                               output_field=DecimalField(max_digits=18, decimal_places=4))
        return Coalesce(Sum(kg), Decimal("0"), output_field=DecimalField(max_digits=18, decimal_places=4))
    return Coalesce(Sum("quantity"), Decimal("0"), output_field=DecimalField(max_digits=18, decimal_places=2))


def to_number(value, metric):
    value = value or 0
    if metric == "tonnage":
        return round(float(value) / 1000, 3)  # kg → tonnes
    if metric == "montant":
        return int(value)
    return round(float(value), 2)


def bucket_start(d, grain):
    if grain == "semaine":
        return d - timedelta(days=d.weekday())
    if grain == "annee":
        return date(d.year, 1, 1)
    return date(d.year, d.month, 1)


def bucket_end(start, grain):
    if grain == "semaine":
        return start + timedelta(days=6)
    if grain == "annee":
        return date(start.year, 12, 31)
    return date(start.year, start.month, calendar.monthrange(start.year, start.month)[1])


def bucket_sequence(start, end, grain):
    current, out = bucket_start(start, grain), []
    while current <= end:
        out.append(current)
        current = bucket_end(current, grain) + timedelta(days=1)
    return out


def bucket_label(start, grain, short=False):
    if grain == "semaine":
        week = start.isocalendar()[1]
        prefix, word = str(_("S")), str(_("Semaine"))  # « S » = abréviation de semaine (W en anglais)
        return f"{prefix}{week}" if short else f"{word} {week} · {formats.date_format(start, 'j M Y')}"
    if grain == "annee":
        return str(start.year)
    return formats.date_format(start, "M Y" if short else "F Y")


def _as_date(value):
    return value.date() if hasattr(value, "date") and callable(value.date) else value


def time_series(qs, f, by_product=False):
    """{bucket_start: valeur} (ou {product_id: {bucket: valeur}}), sans trou."""
    trunc = GRAINS[f.grain][1]
    fields = ["b", "product"] if by_product else ["b"]
    rows = qs.annotate(b=trunc("date")).values(*fields).annotate(v=metric_expression(f.metric)).order_by("b")
    buckets = bucket_sequence(f.start, f.end, f.grain)
    if not by_product:
        values = {_as_date(r["b"]): to_number(r["v"], f.metric) for r in rows}
        return buckets, [values.get(b, 0) for b in buckets]
    per_product = {}
    for r in rows:
        per_product.setdefault(r["product"], {})[_as_date(r["b"])] = to_number(r["v"], f.metric)
    return buckets, {pid: [vals.get(b, 0) for b in buckets] for pid, vals in per_product.items()}


def ranking(qs, f, limit=10):
    rows = list(qs.values("product").annotate(v=metric_expression(f.metric)).order_by("-v")[:limit])
    products = Product.objects.in_bulk([r["product"] for r in rows])
    return [{"product": products[r["product"]], "value": to_number(r["v"], f.metric)} for r in rows if r["product"] in products]


def breakdown(qs, f, field_name, model, limit=10):
    rows = list(qs.exclude(**{f"{field_name}__isnull": True}).values(field_name)
                .annotate(v=metric_expression(f.metric)).order_by("-v")[:limit])
    objs = model.objects.in_bulk([r[field_name] for r in rows])
    return [{"label": str(objs[r[field_name]]), "obj": objs[r[field_name]], "value": to_number(r["v"], f.metric)}
            for r in rows if r[field_name] in objs]


def totals(qs, f):
    agg = qs.aggregate(v=metric_expression(f.metric), n=Count("id"), markets=Count("market", distinct=True))
    return {"value": to_number(agg["v"], f.metric), "sales": agg["n"], "markets": agg["markets"]}


def kpis(f, product=None):
    """Total de la période + comparaison avec la période précédente de même durée."""
    current = totals(base_queryset(f, product), f)
    length = (f.end - f.start).days + 1
    prev_end = f.start - timedelta(days=1)
    previous = totals(base_queryset(f, product, start=prev_end - timedelta(days=length - 1), end=prev_end), f)
    delta = None
    if previous["value"]:
        delta = round((current["value"] - previous["value"]) / previous["value"] * 100, 1)
    return {**current, "previous": previous["value"], "delta": delta}


def default_compared_products(f):
    """Produits comparés par défaut : les plus vendus sur toute la période enregistrée
    (choix stable : la couleur d'un produit ne change pas quand on change de filtre)."""
    rows = (Sale.objects.values("product").annotate(v=metric_expression(f.metric)).order_by("-v")[:MAX_COMPARED])
    return [r["product"] for r in rows]


def filter_choices():
    return {
        "grains": [(k, v[0]) for k, v in GRAINS.items()],
        "metrics": [(k, v["label"]) for k, v in METRICS.items()],
        "periods": PERIODS,
        "cities": City.objects.filter(sales__isnull=False).distinct(),
        "types": MarketType.objects.all(),
        "categories": ProductCategory.objects.all(),
        "all_products": Product.objects.filter(sales__isnull=False).distinct().order_by("order", "name"),
    }
