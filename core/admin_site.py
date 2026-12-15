"""
Site d'administration MIRAP : rubriques dans un ordre métier, pastilles « à traiter »
dans le menu, tableau de bord d'accueil (indicateurs, actions rapides, validations
en attente, activité récente).
"""

from datetime import timedelta

from django.apps import apps
from django.contrib import admin
from django.contrib.admin.models import LogEntry
from django.db.models import Sum
from django.urls import NoReverseMatch, reverse
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

# Rubriques et modèles, dans l'ordre de travail des équipes (les autres suivent).
APP_ORDER = [
    ("marches", ["market", "markettype", "city"]),
    ("produits", ["product", "price", "sale", "productcategory", "producerprofile", "recipe"]),
    ("actualites", ["article", "factcheck", "officialdocument", "album", "video"]),
    ("partenaires", ["partnerapplication", "partner", "tender"]),
    ("core", ["alert", "keyfigure", "page", "faq", "contactmessage", "mission", "governancemember", "office", "sitesettings"]),
    ("auth", ["user", "group"]),
    ("admin", ["logentry"]),
]


def _pending_count(model):
    """Nombre d'éléments qui attendent une action pour ce modèle (None si non concerné)."""
    from core.models import ContactMessage, Publishable
    from partenaires.models import PartnerApplication

    if issubclass(model, Publishable):
        return model.objects.filter(status=Publishable.Status.PENDING).count()
    if model is PartnerApplication:
        return model.objects.filter(state__in=[PartnerApplication.State.RECEIVED, PartnerApplication.State.REVIEW]).count()
    if model is ContactMessage:
        return model.objects.filter(state=ContactMessage.State.NEW).count()
    return None


def _url(name, *args, query=""):
    try:
        return reverse(name, args=args) + (f"?{query}" if query else "")
    except NoReverseMatch:
        return None


class MirapAdminSite(admin.AdminSite):
    site_header = _("Administration MIRAP")
    site_title = _("MIRAP — Administration")
    index_title = _("Tableau de bord")
    index_template = "admin/index.html"

    # --- Menu : ordre métier + pastilles « à traiter » ---------------------
    def get_app_list(self, request, app_label=None):
        app_list = super().get_app_list(request, app_label)
        order = {label: i for i, (label, _models) in enumerate(APP_ORDER)}
        model_order = dict(APP_ORDER)
        for app in app_list:
            wanted = model_order.get(app["app_label"], [])
            app["models"].sort(key=lambda m: (wanted.index(m["object_name"].lower())
                                              if m["object_name"].lower() in wanted else len(wanted), m["name"]))
            total = 0
            for m in app["models"]:
                count = _pending_count(m["model"])
                if count:
                    m["badge"] = count
                    total += count
            app["badge"] = total
        app_list.sort(key=lambda a: (order.get(a["app_label"], len(order)), a["name"]))
        return app_list

    # --- Tableau de bord ---------------------------------------------------
    def index(self, request, extra_context=None):
        extra_context = {**(extra_context or {}), **self.dashboard_context(request)}
        return super().index(request, extra_context)

    def dashboard_context(self, request):
        from core.models import Alert, ContactMessage, Publishable
        from core.roles import is_validator
        from marches.models import Market
        from partenaires.models import PartnerApplication
        from produits.models import Sale

        user = request.user
        today = timezone.localdate()
        can = user.has_perm

        # Contenus en attente de validation (tous les modèles soumis au circuit 7.2)
        pending, pending_total = [], 0
        for model in apps.get_models():
            if not issubclass(model, Publishable) or not can(f"{model._meta.app_label}.view_{model._meta.model_name}"):
                continue
            qs = model.objects.filter(status=Publishable.Status.PENDING)
            n = qs.count()
            pending_total += n
            for obj in qs.select_related("created_by").order_by("-submitted_at", "-updated_at")[:10]:
                pending.append({
                    "obj": obj,
                    "type": model._meta.verbose_name,
                    "author": obj.created_by,
                    "date": obj.submitted_at or obj.updated_at,
                    "url": _url(f"admin:{model._meta.app_label}_{model._meta.model_name}_change", obj.pk),
                })
        pending.sort(key=lambda p: p["date"], reverse=True)

        cards = []
        cards.append({
            "label": _("Contenus à valider"), "value": pending_total, "icon": "check",
            "tone": "warn" if pending_total else "ok",
            "hint": _("en attente de validation") if pending_total else _("rien en attente"),
            "url": "#a-valider" if pending_total else None,
        })
        if can("partenaires.view_partnerapplication"):
            n = PartnerApplication.objects.filter(state__in=[PartnerApplication.State.RECEIVED, PartnerApplication.State.REVIEW]).count()
            cards.append({"label": _("Candidatures à traiter"), "value": n, "icon": "users", "tone": "warn" if n else "ok",
                          "hint": _("reçues ou en étude"),
                          "url": _url("admin:partenaires_partnerapplication_changelist", query="state__exact=recue")})
        if can("core.view_contactmessage"):
            n = ContactMessage.objects.filter(state=ContactMessage.State.NEW).count()
            reports = ContactMessage.objects.filter(state=ContactMessage.State.NEW, subject=ContactMessage.Subject.REPORT).count()
            cards.append({"label": _("Messages non traités"), "value": n, "icon": "mail", "tone": "alert" if reports else ("warn" if n else "ok"),
                          "hint": (_("dont %(n)d signalement(s)") % {"n": reports}) if reports else _("messages de contact"),
                          "url": _url("admin:core_contactmessage_changelist", query="state__exact=new")})
        if can("marches.view_market"):
            soon = Market.objects.published().filter(start_date__gte=today, start_date__lte=today + timedelta(days=30)).count()
            cards.append({"label": _("Marchés à venir"), "value": soon, "icon": "calendar", "tone": "info",
                          "hint": _("dans les 30 prochains jours"),
                          "url": _url("admin:marches_market_changelist", query="etat=a_venir")})
        if can("produits.view_sale"):
            month_start = today.replace(day=1)
            amount = Sale.objects.filter(date__gte=month_start, date__lte=today).aggregate(v=Sum("amount"))["v"] or 0
            cards.append({"label": _("Ventes du mois"), "value": amount, "money": True, "icon": "chart", "tone": "info",
                          "hint": _("chiffre d'affaires depuis le 1er"),
                          "url": _url("admin:produits_sale_stats")})

        alert = Alert.objects.active().first() if can("core.view_alert") else None

        # Actions rapides (selon les droits)
        actions = []
        for perm, name, label, icon in [
            ("marches.add_market", "admin:marches_market_add", _("Nouveau marché"), "calendar"),
            ("produits.add_price", "admin:produits_price_add", _("Nouveau prix"), "tag"),
            ("produits.add_sale", "admin:produits_sale_add", _("Saisir une vente"), "basket"),
            ("actualites.add_article", "admin:actualites_article_add", _("Nouvelle actualité"), "news"),
            ("core.add_alert", "admin:core_alert_add", _("Publier une alerte"), "alert"),
            ("actualites.add_officialdocument", "admin:actualites_officialdocument_add", _("Déposer un document"), "file"),
        ]:
            if can(perm):
                url = _url(name)
                if url:
                    actions.append({"label": label, "url": url, "icon": icon})

        # Activité récente : toute l'équipe pour les validateurs, ses propres actions sinon
        log = LogEntry.objects.select_related("user", "content_type").order_by("-action_time")
        if not is_validator(user):
            log = log.filter(user=user)

        return {
            "dash_cards": cards,
            "dash_alert": alert,
            "dash_actions": actions,
            "dash_pending": pending[:8],
            "dash_pending_total": pending_total,
            "dash_activity": log[:8],
            "dash_activity_all": is_validator(user),
            "dash_stats_url": _url("admin:produits_sale_stats") if can("produits.view_sale") else None,
            "dash_today": today,
        }
