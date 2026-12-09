"""P08 Espace partenaires · P09 Appels d'offres et avis."""

from django.conf import settings
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _

from core.models import Page
from core.notifications import send_templated
from produits.models import ProducerProfile, Product

from .forms import PartnerApplicationForm
from .models import ApplicationAttachment, Partner, PartnerCategory, Tender


def partners_home(request):
    return render(request, "partenaires/index.html", {
        "portraits": ProducerProfile.objects.published().select_related("partner")[:6],
        "partners_count": Partner.directory().count(),
        "tenders": Tender.objects.published()[:3],
    })


def directory(request):
    partners = Partner.directory().prefetch_related("products", "profiles")
    params = {
        "categorie": request.GET.get("categorie", ""),
        "region": request.GET.get("region", ""),
        "produit": request.GET.get("produit", ""),
    }
    if params["categorie"]:
        partners = partners.filter(category=params["categorie"])
    if params["region"]:
        partners = partners.filter(region=params["region"])
    if params["produit"]:
        partners = partners.filter(
            Q(products__slug=params["produit"]) | Q(products_text__icontains=params["produit"])
        ).distinct()
    page = Paginator(partners, 24).get_page(request.GET.get("page"))
    return render(request, "partenaires/directory.html", {
        "page_obj": page,
        "filters": params,
        "categories": PartnerCategory.choices,
        "regions": Partner.directory().exclude(region="").values_list("region", flat=True).distinct().order_by("region"),
        "products": Product.objects.filter(partners__isnull=False).distinct(),
    })


def conditions(request):
    page = Page.objects.published().filter(slug="conditions-partenariat").first()
    return render(request, "partenaires/conditions.html", {"page": page})


def apply(request):
    if request.method == "POST":
        form = PartnerApplicationForm(request.POST, request.FILES)
        if form.is_valid():
            with transaction.atomic():
                application = form.save()
                for f in form.cleaned_data["attachments"]:
                    ApplicationAttachment.objects.create(application=application, file=f)
            ctx = {"application": application}
            # Accusé de réception au candidat + notification à la MIRAP
            send_templated(
                _("Accusé de réception — candidature de partenariat MIRAP"),
                "emails/application_ack.txt", ctx, [application.email],
            )
            send_templated(
                _("Nouvelle candidature de partenariat : %s") % application.organization,
                "emails/application_notify.txt",
                {**ctx, "admin_url": request.build_absolute_uri(
                    f"/admin/partenaires/partnerapplication/{application.pk}/change/"
                )},
                [settings.PARTNERSHIP_EMAIL],
            )
            request.session["application_ref"] = application.reference
            return redirect("partenaires:apply_done")
    else:
        form = PartnerApplicationForm()
    return render(request, "partenaires/apply.html", {"form": form})


def apply_done(request):
    return render(request, "partenaires/apply_done.html", {
        "reference": request.session.pop("application_ref", None),
    })


def partner_detail(request, slug):
    """Fiche publique d'un partenaire : sa présentation telle que saisie dans l'admin."""
    partner = get_object_or_404(Partner.directory().prefetch_related("products", "profiles"), slug=slug)
    return render(request, "partenaires/partner_detail.html", {
        "partner": partner,
        "portrait": partner.public_profile,
        "share_url": request.build_absolute_uri(partner.get_absolute_url()),
    })


def portraits(request):
    items = ProducerProfile.objects.published().select_related("partner").prefetch_related("products")
    page = Paginator(items, 12).get_page(request.GET.get("page"))
    return render(request, "partenaires/portraits.html", {"page_obj": page})


def portrait_detail(request, slug):
    portrait = get_object_or_404(
        ProducerProfile.objects.published().select_related("partner").prefetch_related("products"), slug=slug
    )
    others = ProducerProfile.objects.published().exclude(pk=portrait.pk)[:3]
    return render(request, "partenaires/portrait_detail.html", {
        "portrait": portrait,
        "others": others,
        "share_url": request.build_absolute_uri(portrait.get_absolute_url()),
    })


def tender_list(request):
    tenders = Tender.objects.published().prefetch_related("documents")
    state = request.GET.get("statut", "")
    if state:
        tenders = [t for t in tenders if t.state == state]
    page = Paginator(tenders, 15).get_page(request.GET.get("page"))
    return render(request, "partenaires/tender_list.html", {
        "page_obj": page,
        "state": state,
        "states": Tender.State.choices,
    })


def tender_detail(request, slug):
    tender = get_object_or_404(Tender.objects.published().prefetch_related("documents"), slug=slug)
    return render(request, "partenaires/tender_detail.html", {"tender": tender})
