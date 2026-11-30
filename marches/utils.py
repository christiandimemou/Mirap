"""Outils partagés : grille de calendrier mensuel et filtres des marchés."""

import calendar
from datetime import date, timedelta

from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from .models import City, Market, MarketType


def month_bounds(year, month):
    last = calendar.monthrange(year, month)[1]
    return date(year, month, 1), date(year, month, last)


def shift_month(year, month, delta):
    index = year * 12 + (month - 1) + delta
    return index // 12, index % 12 + 1


def build_month_grid(year, month, markets):
    """Semaines du mois (lundi → dimanche) avec les activités de chaque jour.
    Les témoins de vente permanents ne colorent pas tous les jours : seule leur
    date d'ouverture est marquée."""
    today = timezone.localdate()
    weeks = []
    for week in calendar.Calendar(firstweekday=0).monthdatescalendar(year, month):
        days = []
        for day in week:
            events = [
                m for m in markets
                if (m.end_date is None and m.start_date == day) or (m.end_date is not None and m.occurs_on(day))
            ]
            days.append({
                "date": day,
                "in_month": day.month == month,
                "is_today": day == today,
                "events": events,
            })
        weeks.append(days)
    return weeks


def parse_year_month(request):
    today = timezone.localdate()
    try:
        year = int(request.GET.get("annee", today.year))
        month = int(request.GET.get("mois", today.month))
        date(year, month, 1)
    except (TypeError, ValueError):
        year, month = today.year, today.month
    return year, month


def filter_markets(request, queryset=None, apply_period=True):
    """Filtres communs : type, ville, période ; renvoie (queryset, filtres actifs)."""
    qs = queryset if queryset is not None else Market.objects.published()
    qs = qs.select_related("market_type", "city").prefetch_related("products")
    today = timezone.localdate()
    params = {
        "type": request.GET.get("type", ""),
        "ville": request.GET.get("ville", ""),
        "periode": request.GET.get("periode", ""),
        "tri": request.GET.get("tri", "date"),
    }
    if params["type"]:
        qs = qs.filter(market_type__slug=params["type"])
    if params["ville"]:
        qs = qs.filter(city__slug=params["ville"])

    periode = params["periode"] if apply_period else "tout"
    if periode == "tout":
        pass
    elif periode == "en-cours":
        qs = qs.ongoing(today)
    elif periode == "ce-mois":
        qs = qs.overlapping(*month_bounds(today.year, today.month))
    elif periode == "mois-prochain":
        y, m = shift_month(today.year, today.month, 1)
        qs = qs.overlapping(*month_bounds(y, m))
    elif periode == "fin-de-mois":
        qs = qs.overlapping(today, month_bounds(today.year, today.month)[1])
    elif periode == "historique":
        qs = qs.finished(today)
    else:
        qs = qs.current_and_upcoming(today)

    if params["tri"] == "-date" or periode == "historique":
        qs = qs.order_by("-start_date")
    else:
        qs = qs.order_by("start_date")
    return qs, params


def filter_choices():
    return {
        "types": MarketType.objects.all(),
        "cities": City.objects.filter(markets__isnull=False).distinct(),
        "periods": [
            ("", _("À venir et en cours")),
            ("en-cours", _("En cours")),
            ("ce-mois", _("Ce mois-ci")),
            ("fin-de-mois", _("Fin de mois")),
            ("mois-prochain", _("Mois prochain")),
            ("historique", _("Historique (terminés)")),
        ],
    }


def is_last_week_of_month(day=None):
    day = day or timezone.localdate()
    return (day + timedelta(days=7)).month != day.month
