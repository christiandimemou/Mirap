"""Tableau de bord « Statistiques des ventes » (espace d'administration, accès équipe)."""

from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils.translation import gettext as _

from marches.models import City, Market, MarketType

from . import stats
from .models import Product


def _stats_url(name, f, *args, **params):
    return f"{reverse(name, args=args)}?{f.params(**params)}"


def _with_pct(rows):
    top = max((r["value"] for r in rows), default=0)
    for r in rows:
        r["pct"] = round(r["value"] / top * 100, 1) if top else 0
    return rows


def _linked(rows, make_url):
    for r in rows:
        r["url"] = make_url(r["obj"])
    return rows


def _detail_context(f, product=None):
    """Détail d'une période cliquée sur la courbe (paramètre ?detail=AAAA-MM-JJ)."""
    if not f.detail:
        return {}
    start = stats.bucket_start(f.detail, f.grain)
    end = stats.bucket_end(start, f.grain)
    qs = stats.base_queryset(f, product, start=start, end=end)
    return {
        "detail": {
            "label": stats.bucket_label(start, f.grain),
            "start": start,
            "end": end,
            "totals": stats.totals(qs, f),
            "ranking": _with_pct(stats.ranking(qs, f, limit=20)) if product is None else [],
            "sales": qs.select_related("product", "market", "city", "market_type").order_by("-date", "product__order")[:200],
        }
    }


def _series_payload(f, buckets, values):
    from django.utils import timezone

    today = timezone.localdate()
    partial = bool(buckets) and buckets[-1] <= today < stats.bucket_end(buckets[-1], f.grain)
    return {
        "partialLast": partial,
        "labels": [str(stats.bucket_label(b, f.grain, short=True)) for b in buckets],
        "fullLabels": [str(stats.bucket_label(b, f.grain)) for b in buckets],
        "buckets": [b.isoformat() for b in buckets],
        "values": values,
    }


def _common(request, model_admin, f, title):
    return {
        **model_admin.admin_site.each_context(request),
        "opts": model_admin.model._meta,
        "title": title,
        "f": f,
        "metric": f.metric_info,
        **stats.filter_choices(),
    }


def sales_dashboard(request, model_admin):
    if not model_admin.has_view_permission(request):
        raise PermissionDenied
    f = stats.StatsFilter.from_request(request)
    qs = stats.base_queryset(f)

    buckets, values = stats.time_series(qs, f)
    _b, per_product_all = stats.time_series(qs, f, by_product=True)
    compared_ids = f.products or stats.default_compared_products(f)
    names = Product.objects.in_bulk(set(per_product_all) | set(compared_ids))

    # Produit le plus vendu de chaque période (vue tableau)
    top_per_bucket = []
    for i, _bucket in enumerate(buckets):
        best_id, best = max(per_product_all.items(), key=lambda kv: kv[1][i], default=(None, None))
        top_per_bucket.append(names.get(best_id) if best and best[i] > 0 else None)

    # Produits comparés : couleur attribuée selon l'ordre de sélection (stable)
    compared = [
        {
            "id": pid,
            "name": str(names[pid]),
            "values": per_product_all.get(pid, [0] * len(buckets)),
            "url": _stats_url("admin:produits_sale_stats_product", f, pid),
        }
        for pid in compared_ids if pid in names
    ]
    rank = stats.ranking(qs, f, limit=10)
    top_value = rank[0]["value"] if rank else 0
    for row in rank:
        row["url"] = _stats_url("admin:produits_sale_stats_product", f, row["product"].pk)
        row["pct"] = round(row["value"] / top_value * 100, 1) if top_value else 0

    chart = {
        **_series_payload(f, buckets, values),
        "metric": f.metric, "unit": str(f.metric_info["unit"]), "seriesLabel": str(f.metric_info["label"]),
        "detailBase": f"?{f.params()}&detail=",
        "compared": compared,
        "ranking": [{"name": str(r["product"]), "value": r["value"], "url": r["url"]} for r in rank],
    }
    context = _common(request, model_admin, f, _("Statistiques des ventes"))
    context.update({
        "kpi": stats.kpis(f),
        "top_product": rank[0] if rank else None,
        "rows": list(zip(chart["fullLabels"], buckets, values, top_per_bucket)),
        "compared": compared,
        "compared_ids": [c["id"] for c in compared],
        "ranking_rows": rank,
        "chart": chart,
        "reset_url": reverse("admin:produits_sale_stats"),
        **_detail_context(f),
    })
    return render(request, "admin/produits/sale/stats.html", context)


def product_stats(request, model_admin, pk):
    if not model_admin.has_view_permission(request):
        raise PermissionDenied
    product = get_object_or_404(Product, pk=pk)
    f = stats.StatsFilter.from_request(request)
    qs = stats.base_queryset(f, product)
    buckets, values = stats.time_series(qs, f)

    def with_bars(rows):
        top = max((r["value"] for r in rows), default=0) or 1
        for r in rows:
            r["pct"] = round(r["value"] / top * 100, 1)
        return rows

    chart = {
        **_series_payload(f, buckets, values),
        "metric": f.metric, "unit": str(f.metric_info["unit"]), "seriesLabel": str(product),
        "detailBase": f"?{f.params()}&detail=",
        "compared": [], "ranking": [],
    }
    context = _common(request, model_admin, f, _("Statistiques : %(name)s") % {"name": product})
    context.update({
        "product": product,
        "kpi": stats.kpis(f, product),
        "rows": list(zip(chart["fullLabels"], buckets, values)),
        "by_city": with_bars(_linked(stats.breakdown(qs, f, "city", City), lambda o: _stats_url("admin:produits_sale_stats_product", f, product.pk, ville=o.slug))),
        "by_type": with_bars(_linked(stats.breakdown(qs, f, "market_type", MarketType), lambda o: _stats_url("admin:produits_sale_stats_product", f, product.pk, type=o.slug))),
        "by_market": with_bars(_linked(stats.breakdown(qs, f, "market", Market), lambda o: reverse("admin:marches_market_change", args=[o.pk]))),
        "chart": chart,
        "back_url": f"{reverse('admin:produits_sale_stats')}?{f.params()}",
        "reset_url": reverse("admin:produits_sale_stats_product", args=[product.pk]),
        "recent_sales": qs.select_related("product", "market", "city", "market_type").order_by("-date")[:50],
        **_detail_context(f, product),
    })
    return render(request, "admin/produits/sale/stats_product.html", context)
