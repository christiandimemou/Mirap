"""P01 Accueil · P02 La MIRAP · P13 FAQ · P14 Contact · P15 Pages réglementaires · F06 Recherche."""

from django.conf import settings
from django.db.models import Q
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _
from django.contrib import messages
from django.utils.translation import gettext_lazy as _lazy
from django.views.decorators.http import require_GET, require_POST

from actualites.models import Article, FactCheck, OfficialDocument
from marches.models import City, Market, MarketType
from marches.utils import build_month_grid, is_last_week_of_month, month_bounds
from partenaires.models import Partner
from produits.models import Product
from produits.views import latest_prices, published_prices

from .forms import ContactForm
from .models import FAQ, GovernanceMember, KeyFigure, Mission, Office, Page
from .notifications import send_templated
from .utils import add_heading_ids


# ---------------------------------------------------------------------------
# P01 — Accueil
# ---------------------------------------------------------------------------
def home(request):
    today = timezone.localdate()
    first, last = month_bounds(today.year, today.month)
    markets = Market.objects.published().select_related("market_type", "city")

    # Bloc d'accueil : prochain Marché MIRAP (mis en avant, sinon le plus proche ;
    # les témoins de vente permanents ne sont pas « le prochain marché »).
    next_qs = markets.current_and_upcoming(today).exclude(market_type__code=MarketType.Code.WITNESS)
    next_market = (
        next_qs.filter(is_featured=True).order_by("start_date").first()
        or next_qs.filter(start_date__gte=today).order_by("start_date").first()
        or next_qs.order_by("start_date").first()
    )

    month_markets = list(markets.overlapping(first, last).order_by("start_date"))
    activities = (
        markets.current_and_upcoming(today)
        .exclude(end_date__isnull=True, start_date__lt=today)
        .order_by("start_date")[:5]
    )

    # Mise en avant des marchés de fin de mois pendant la dernière semaine
    end_of_month = []
    if is_last_week_of_month(today):
        end_of_month = [
            m for m in month_markets
            if m.market_type.code == MarketType.Code.PERIODIC and (m.end_date is None or m.end_date >= today)
        ]

    # Produits et prix (filtres type de marché / ville)
    price_qs = published_prices()
    sel_type, sel_city = request.GET.get("type", ""), request.GET.get("ville", "")
    if sel_type:
        price_qs = price_qs.filter(market_type__slug=sel_type)
    if sel_city:
        price_qs = price_qs.filter(Q(city__slug=sel_city) | Q(city__isnull=True))
    prices = latest_prices(price_qs)
    home_prices, seen = [], set()
    for p in sorted(prices, key=lambda p: (p.product.order, p.product.name)):
        if p.product_id not in seen:  # une carte par produit
            seen.add(p.product_id)
            home_prices.append(p)

    updated = [p.published_at or p.updated_at for p in home_prices[:4]]

    return render(request, "core/home.html", {
        "prices_updated_at": max(updated) if updated else None,
        "fact_check": FactCheck.objects.published().first(),
        "next_market": next_market,
        "home_prices": home_prices[:4],
        "price_filters": {"type": sel_type, "ville": sel_city},
        "cities": City.objects.filter(prices__isnull=False).distinct(),
        "month_markets": month_markets,
        "end_of_month_markets": end_of_month,
        "activities": activities,
        "mini_calendar": build_month_grid(today.year, today.month, month_markets),
        "month_date": first,
        "key_figures": KeyFigure.objects.filter(is_visible=True),
        "latest_articles": Article.objects.published()[:3],
        "partners": Partner.directory().filter(show_on_home=True).exclude(logo="").prefetch_related("profiles")[:10],
    })


# ---------------------------------------------------------------------------
# P02 — La MIRAP
# ---------------------------------------------------------------------------
def _page_or_none(slug):
    return Page.objects.published().filter(slug=slug).first()


def institution(request):
    return render(request, "core/institution/index.html", {
        "page": _page_or_none("presentation"),
        "missions": Mission.objects.all(),
        "key_figures": KeyFigure.objects.filter(is_visible=True),
        "word": _page_or_none("mot-administrateur"),
    })


def presentation(request):
    return render(request, "core/institution/presentation.html", {
        "page": _page_or_none("presentation"),
        "key_figures": KeyFigure.objects.filter(is_visible=True),
    })


def missions(request):
    return render(request, "core/institution/missions.html", {"missions": Mission.objects.all()})


def governance(request):
    return render(request, "core/institution/governance.html", {
        "page": _page_or_none("gouvernance"),
        "members": GovernanceMember.objects.all(),
        "offices": Office.objects.all(),
    })


def director_word(request):
    return render(request, "core/institution/director_word.html", {
        "page": _page_or_none("mot-administrateur"),
        "director": GovernanceMember.objects.order_by("order").first(),
    })


# ---------------------------------------------------------------------------
# P13 — FAQ
# ---------------------------------------------------------------------------
def faq(request):
    themes = []
    items = FAQ.objects.published()
    for code, label in FAQ.Theme.choices:
        entries = [f for f in items if f.theme == code]
        if entries:
            themes.append({"code": code, "label": label, "items": entries})
    return render(request, "core/faq.html", {"themes": themes})


# ---------------------------------------------------------------------------
# P14 — Contact et signalement
# ---------------------------------------------------------------------------
def contact(request):
    initial = {}
    if request.GET.get("objet") in dict(ContactForm.base_fields["subject"].choices):
        initial["subject"] = request.GET["objet"]

    if request.method == "POST":
        form = ContactForm(request.POST, request.FILES)
        if form.is_valid():
            msg = form.save()
            ctx = {"msg": msg}
            recipient = settings.CONTACT_ROUTING.get(msg.subject, settings.CONTACT_ROUTING["info"])
            send_templated(
                f"[Site MIRAP] {msg.get_subject_display()} — {msg.name}",
                "emails/contact_notify.txt",
                {**ctx, "admin_url": request.build_absolute_uri(msg.get_absolute_url())},
                [recipient],
            )
            send_templated(_("Accusé de réception — MIRAP"), "emails/contact_ack.txt", ctx, [msg.email])
            return redirect("core:contact_done")
    else:
        form = ContactForm(initial=initial)
    return render(request, "core/contact.html", {"form": form, "offices": Office.objects.all()})


def contact_done(request):
    return render(request, "core/contact_done.html")


# ---------------------------------------------------------------------------
# P15 — Pages réglementaires
# ---------------------------------------------------------------------------
# Libellé court (fil d'Ariane, pied de page) de chaque page réglementaire
LEGAL_PAGES = {
    "mentions-legales": _lazy("Mentions légales"),
    "confidentialite": _lazy("Confidentialité et cookies"),
    "conditions-utilisation": _lazy("Conditions d'utilisation"),
}
COOKIE_CONSENT = "cookie_consent"


def legal_page(request, slug):
    if slug not in LEGAL_PAGES:
        raise Http404
    page = get_object_or_404(Page.objects.published(), slug=slug)
    body, toc = add_heading_ids(page.body)
    return render(request, "core/legal.html", {
        "page": page,
        "body": body,
        "toc": toc,
        "crumb": LEGAL_PAGES[slug],
        "show_cookie_form": slug == "confidentialite",
    })


@require_POST
def cookie_preferences(request):
    """Enregistre le choix du visiteur : cookies de mesure d'audience acceptés ou non."""
    target = request.POST.get("next") or "/"
    if not url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()}):
        target = "/"
    analytics = request.POST.get("analytics") == "1"
    messages.success(request, _("Vos préférences de cookies ont été enregistrées."))
    response = redirect(target)
    response.set_cookie(COOKIE_CONSENT, "analytics" if analytics else "necessary",
                        max_age=60 * 60 * 24 * 180, samesite="Lax", secure=request.is_secure())
    return response


def toggle_lite(request):
    """« Version légère » : sans polices web ni images décoratives (connexions lentes)."""
    target = request.GET.get("next", "/")
    if not url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()}):
        target = "/"
    response = redirect(target)
    if request.COOKIES.get("lite") == "1":
        response.delete_cookie("lite")
    else:
        response.set_cookie("lite", "1", max_age=60 * 60 * 24 * 365, samesite="Lax")
    return response


def sitemap_page(request):
    return render(request, "core/sitemap.html", {"market_types": MarketType.objects.all()})


@require_GET
def robots_txt(request):
    lines = [
        "User-agent: *",
        "Disallow: /admin/",
        f"Sitemap: {request.build_absolute_uri('/sitemap.xml')}",
    ]
    return HttpResponse("\n".join(lines), content_type="text/plain")


# ---------------------------------------------------------------------------
# F06 — Recherche interne
# ---------------------------------------------------------------------------
def search(request):
    q = request.GET.get("q", "").strip()
    results = {}
    if len(q) >= 2:
        results = {
            "products": Product.objects.filter(is_active=True).filter(
                Q(name__icontains=q) | Q(category__name__icontains=q) | Q(description__icontains=q)
            )[:10],
            "markets": Market.objects.published().select_related("market_type", "city").filter(
                Q(title__icontains=q) | Q(city__name__icontains=q) | Q(district__icontains=q) | Q(site__icontains=q)
            ).order_by("-start_date")[:10],
            "articles": Article.objects.published().filter(
                Q(title__icontains=q) | Q(summary__icontains=q) | Q(body__icontains=q)
            )[:10],
            "documents": OfficialDocument.objects.published().filter(
                Q(title__icontains=q) | Q(description__icontains=q)
            )[:10],
        }
    total = sum(len(v) for v in results.values())
    return render(request, "core/search.html", {"q": q, "results": results, "total": total})
