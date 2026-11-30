"""P03 Nos marchés · P05 Carte des points de vente · P06 Calendrier."""

from datetime import datetime, timedelta, timezone as dt_timezone

from django.core.paginator import Paginator
from django.db.models import Q
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.cache import cache_page
from django.views.decorators.http import require_GET

from produits.models import Price

from .models import Market, MarketType
from .utils import (
    build_month_grid,
    filter_choices,
    filter_markets,
    month_bounds,
    parse_year_month,
    shift_month,
)


def _published():
    return Market.objects.published().select_related("market_type", "city")


# ---------------------------------------------------------------------------
# P03 — Nos marchés
# ---------------------------------------------------------------------------
def market_index(request):
    """Page d'ensemble : les 4 types, avec les prochains marchés de chacun,
    puis la liste filtrable."""
    today = timezone.localdate()
    types = []
    for mtype in MarketType.objects.all():
        upcoming = _published().filter(market_type=mtype).current_and_upcoming(today).order_by("start_date")[:3]
        types.append({"type": mtype, "markets": upcoming})

    markets, filters = filter_markets(request)
    page = Paginator(markets, 12).get_page(request.GET.get("page"))
    return render(request, "marches/index.html", {
        "types_overview": types,
        "page_obj": page,
        "filters": filters,
        **filter_choices(),
    })


def market_type_list(request, slug):
    mtype = get_object_or_404(MarketType, slug=slug)
    markets, filters = filter_markets(request, Market.objects.published().filter(market_type=mtype))
    page = Paginator(markets, 12).get_page(request.GET.get("page"))
    return render(request, "marches/type_list.html", {
        "market_type": mtype,
        "page_obj": page,
        "filters": filters,
        **filter_choices(),
    })


def market_detail(request, slug):
    market = get_object_or_404(
        _published().prefetch_related("photos", "products"),
        slug=slug,
    )
    # Prix applicables : derniers prix publiés pour ce type de marché et cette ville
    prices = {}
    price_qs = (
        Price.objects.published()
        .filter(product__in=market.products.all(), market_type=market.market_type)
        .filter(Q(city=market.city) | Q(city__isnull=True))
        .select_related("product")
        .order_by("-effective_date", "-pk")
    )
    for price in price_qs:
        prices.setdefault(price.product_id, price)

    products = [{"product": p, "price": prices.get(p.pk)} for p in market.products.all()]
    related = (
        _published().filter(market_type=market.market_type).current_and_upcoming()
        .exclude(pk=market.pk).order_by("start_date")[:3]
    )
    return render(request, "marches/detail.html", {
        "market": market,
        "products": products,
        "related": related,
        "share_url": request.build_absolute_uri(market.get_absolute_url()),
        "event_json": market.to_event_dict(request),
    })


def _ics_escape(text):
    return (text or "").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def market_ics(request, slug):
    """« Ajouter à mon agenda » : export iCalendar d'une activité."""
    market = get_object_or_404(_published(), slug=slug)
    end = (market.end_date or market.start_date) + timedelta(days=1)
    stamp = datetime.now(tz=dt_timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//MIRAP//Site institutionnel//FR",
        "CALSCALE:GREGORIAN",
        "BEGIN:VEVENT",
        f"UID:marche-{market.pk}@mirap.cm",
        f"DTSTAMP:{stamp}",
        f"DTSTART;VALUE=DATE:{market.start_date:%Y%m%d}",
        f"DTEND;VALUE=DATE:{end:%Y%m%d}",
        f"SUMMARY:{_ics_escape(market.title)}",
        f"LOCATION:{_ics_escape(market.location_label)}",
        f"DESCRIPTION:{_ics_escape(market.market_type.name + ' — ' + (market.hours_label or ''))}\\n"
        f"{request.build_absolute_uri(market.get_absolute_url())}",
    ]
    if market.has_coordinates:
        lines.append(f"GEO:{market.latitude};{market.longitude}")
    lines += ["END:VEVENT", "END:VCALENDAR"]
    response = HttpResponse("\r\n".join(lines) + "\r\n", content_type="text/calendar; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{market.slug}.ics"'
    return response


def market_qr(request, slug):
    """QR code SVG de la fiche marché, à imprimer sur les affiches."""
    import io

    import segno

    market = get_object_or_404(_published(), slug=slug)
    buffer = io.BytesIO()
    segno.make(request.build_absolute_uri(market.get_absolute_url()), error="m").save(
        buffer, kind="svg", scale=10, border=2, dark="#2B2B2B"
    )
    response = HttpResponse(buffer.getvalue(), content_type="image/svg+xml")
    response["Content-Disposition"] = f'inline; filename="qr-{market.slug}.svg"'
    return response


# ---------------------------------------------------------------------------
# P06 — Calendrier des activités
# ---------------------------------------------------------------------------
def calendar_view(request):
    year, month = parse_year_month(request)
    first, last = month_bounds(year, month)
    markets_qs, filters = filter_markets(request, Market.objects.published().overlapping(first, last), apply_period=False)
    markets = list(markets_qs.order_by("start_date"))

    grid = build_month_grid(year, month, markets)
    # Données des jours pour la fenêtre de détail (JS), sans requête supplémentaire
    days_data = {}
    for week in grid:
        for day in week:
            if day["in_month"] and day["events"]:
                days_data[day["date"].isoformat()] = [m.to_event_dict() for m in day["events"]]

    prev_y, prev_m = shift_month(year, month, -1)
    next_y, next_m = shift_month(year, month, 1)
    return render(request, "marches/calendar.html", {
        "grid": grid,
        "month_date": first,
        "markets": markets,  # vue liste chronologique (mobile / sans JS)
        "month_hidden": {"annee": year, "mois": month},
        "days_data": days_data,
        "prev": {"annee": prev_y, "mois": prev_m},
        "next": {"annee": next_y, "mois": next_m},
        "filters": filters,
        **filter_choices(),
    })


# ---------------------------------------------------------------------------
# P05 — Carte des points de vente
# ---------------------------------------------------------------------------
def map_view(request):
    markets, filters = filter_markets(request)
    q = request.GET.get("q", "").strip()
    if q:
        markets = markets.filter(Q(city__name__icontains=q) | Q(district__icontains=q) | Q(site__icontains=q))
    markets = list(markets)
    return render(request, "marches/map.html", {
        "markets": markets,
        "points": [m.to_event_dict() for m in markets if m.has_coordinates],
        "q": q,
        "filters": filters,
        **filter_choices(),
    })


# ---------------------------------------------------------------------------
# API JSON (calendrier, carte, future application mobile)
# ---------------------------------------------------------------------------
@require_GET
@cache_page(60 * 5)
def events_api(request):
    qs = Market.objects.published()
    if request.GET.get("annee") and request.GET.get("mois"):
        year, month = parse_year_month(request)
        markets, _filters = filter_markets(request, qs.overlapping(*month_bounds(year, month)), apply_period=False)
    else:
        markets, _filters = filter_markets(request, qs)
    return JsonResponse({"results": [m.to_event_dict(request) for m in markets[:500]]})
