from urllib.parse import quote

import segno

from django import template
from django.urls import translate_url
from django.utils.html import format_html
from django.utils.safestring import mark_safe

register = template.Library()


@register.simple_tag(takes_context=True)
def lang_url(context, lang_code):
    """URL de la page courante dans une autre langue (hreflang, sélecteur FR/EN)."""
    request = context["request"]
    return translate_url(request.get_full_path(), lang_code)


@register.simple_tag(takes_context=True)
def url_replace(context, **kwargs):
    """Conserve les filtres GET en changeant un paramètre (pagination, tri)."""
    query = context["request"].GET.copy()
    for key, value in kwargs.items():
        if value in (None, ""):
            query.pop(key, None)
        else:
            query[key] = value
    encoded = query.urlencode()
    return f"?{encoded}" if encoded else "?"


@register.simple_tag
def whatsapp_share(url, text=""):
    return f"https://wa.me/?text={quote(f'{text} {url}'.strip())}"


@register.simple_tag
def facebook_share(url):
    return f"https://www.facebook.com/sharer/sharer.php?u={quote(url, safe='')}"


@register.simple_tag
def type_badge(market_type):
    """Badge du type de marché (charte, 05 — badges des types de marchés)."""
    if not market_type:
        return ""
    label = market_type.name
    return format_html(
        '<span class="badge badge--type badge--{}" style="--badge:{};--badge-text:{}">{}</span>',
        market_type.code, market_type.color, market_type.badge_text_color, label,
    )


@register.simple_tag(takes_context=True)
def qr_svg(context, path, scale=4, label=""):
    """QR code SVG en ligne pointant vers l'URL absolue de `path`."""
    request = context.get("request")
    url = request.build_absolute_uri(path) if request else path
    qr = segno.make(url, error="m")
    return mark_safe(qr.svg_inline(scale=scale, border=1, dark="#2B2B2B", light="#FFFFFF",
                                   svgclass="qr", title=label or url))


@register.filter
def fcfa(value):
    """12500 → « 12 500 FCFA »."""
    try:
        return f"{int(value):,}".replace(",", " ") + " FCFA"
    except (TypeError, ValueError):
        return value


@register.filter
def stat(value, metric):
    """Valeur statistique formatée selon l'indicateur : FCFA, tonnes ou unités."""
    from django.utils.formats import number_format

    if value is None:
        return "—"
    if metric == "montant":
        return fcfa(value)
    if metric == "tonnage":
        return f"{number_format(value, decimal_pos=1, force_grouping=True)} t"
    decimals = 0 if float(value).is_integer() else 1
    return number_format(value, decimal_pos=decimals, force_grouping=True)


@register.filter
def index(sequence, i):
    try:
        return sequence[int(i)]
    except (IndexError, TypeError, ValueError):
        return None


@register.simple_tag
def asset(path):
    """URL d'un fichier statique avec un numéro de version (date de modification) en développement :
    le navigateur recharge le CSS / JS dès qu'il change, sans vider le cache à la main.
    En production, ManifestStaticFilesStorage ajoute déjà une empreinte au nom du fichier."""
    import os

    from django.conf import settings
    from django.templatetags.static import static

    url = static(path)
    if settings.DEBUG:
        from django.contrib.staticfiles import finders

        found = finders.find(path)
        if found:
            url += f"?v={int(os.path.getmtime(found))}"
    return url


@register.filter
def compact(value):
    """Nombre compact pour les tuiles : 1 284 · 33,6 M · 1,2 Md."""
    from core.key_figures import format_number

    try:
        return format_number(float(value), "")
    except (TypeError, ValueError):
        return value
