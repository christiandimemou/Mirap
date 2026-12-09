"""P04 Produits et prix · P07 Produits du terroir."""

from django.db.models import Q
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.utils.translation import gettext as _

from marches.models import City, MarketType

from .models import Price, ProducerProfile, Product, ProductCategory, Recipe


def latest_prices(queryset):
    """Ne garde que le dernier prix publié par (produit, type de marché, ville)."""
    seen, result = set(), []
    for price in queryset.order_by("-effective_date", "-pk"):
        key = (price.product_id, price.market_type_id, price.city_id)
        if key not in seen:
            seen.add(key)
            result.append(price)
    return result


def price_filters(request, queryset):
    params = {
        "categorie": request.GET.get("categorie", ""),
        "type": request.GET.get("type", ""),
        "ville": request.GET.get("ville", ""),
        "q": request.GET.get("q", "").strip(),
    }
    if params["categorie"]:
        queryset = queryset.filter(product__category__slug=params["categorie"])
    if params["type"]:
        queryset = queryset.filter(market_type__slug=params["type"])
    if params["ville"]:
        # Un prix sans ville s'applique partout
        queryset = queryset.filter(Q(city__slug=params["ville"]) | Q(city__isnull=True))
    if params["q"]:
        queryset = queryset.filter(
            Q(product__name__icontains=params["q"]) | Q(product__category__name__icontains=params["q"])
        )
    return queryset, params


def published_prices():
    return Price.objects.published().filter(product__is_active=True).select_related(
        "product", "product__category", "market_type", "city"
    )


def price_list(request):
    prices_qs, params = price_filters(request, published_prices())
    prices = sorted(latest_prices(prices_qs), key=lambda p: (p.product.order, p.product.name, p.amount))
    return render(request, "produits/price_list.html", {
        "prices": prices,
        "filters": params,
        "categories": ProductCategory.objects.all(),
        "types": MarketType.objects.all(),
        "cities": City.objects.filter(prices__isnull=False).distinct(),
    })


def product_detail(request, slug):
    product = get_object_or_404(Product.objects.select_related("category"), slug=slug, is_active=True)
    history = (
        Price.objects.published().filter(product=product)
        .select_related("market_type", "city").order_by("effective_date", "pk")
    )
    # Une série par (type de marché, ville) : un prix reste en vigueur jusqu'au suivant (courbe en escalier)
    series = {}
    for p in history:
        key = (p.market_type.order, p.market_type_id, p.city.name if p.city else "")
        label = f"{p.market_type.name} — {p.city.name if p.city else _('Toutes villes')}"
        series.setdefault(key, {"name": label, "points": []})
        series[key]["points"].append({"x": p.effective_date.isoformat(), "y": p.amount})
    ordered = [series[k] for k in sorted(series)]
    # 4 courbes au plus (palette validée) : les plus récemment mises à jour ; toutes restent dans le tableau
    shown = sorted(ordered, key=lambda s: s["points"][-1]["x"], reverse=True)[:4]
    shown = [s for s in ordered if s in shown]
    upcoming = product.markets.published().current_and_upcoming().select_related("market_type", "city")[:6]
    return render(request, "produits/product_detail.html", {
        "product": product,
        "current_prices": product.current_prices(),
        "history_chart": {"series": shown, "today": timezone.localdate().isoformat()} if ordered else None,
        "history_hidden": len(ordered) - len(shown),
        "history_rows": history.order_by("-effective_date", "market_type__order"),
        "markets": upcoming,
    })


def terroir(request):
    """P07 — Produits du terroir."""
    products = Product.objects.filter(is_local=True, is_active=True).select_related("category")
    return render(request, "produits/terroir.html", {
        "products": products,
        "producers": ProducerProfile.objects.published().prefetch_related("products")[:12],
        "recipes": Recipe.objects.published()[:6],
    })


def recipe_detail(request, slug):
    recipe = get_object_or_404(Recipe.objects.published().prefetch_related("products"), slug=slug)
    return render(request, "produits/recipe_detail.html", {"recipe": recipe})
