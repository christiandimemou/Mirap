"""Traitement d'une candidature acceptée : fiche annuaire + portrait du partenaire."""

from urllib.parse import urlencode

from django.urls import reverse

from produits.models import ProducerProfile, Product

from .models import Partner


def match_products(text):
    """Produits du catalogue cités dans le texte libre « produits proposés »."""
    text = (text or "").lower()
    return [p for p in Product.objects.filter(is_active=True) if p.name_fr and p.name_fr.lower() in text]


def create_partner_from_application(application, user):
    """Crée (une seule fois) la fiche annuaire du partenaire accepté.
    Elle n'est publiée que si le candidat a donné son accord de publication."""
    if application.partner_id:
        return application.partner
    partner = Partner(
        name=application.organization,
        category=application.partner_type,
        region=application.region,
        products_text=application.products_offered[:300],
        phone=application.phone,
        email=application.email,
        publication_consent=application.accepts_publication,
        created_by=user,
    )
    if application.accepts_publication:
        partner.approve(user)
    partner.save()
    partner.products.set(match_products(application.products_offered))
    application.partner = partner
    application.save(update_fields=["partner"])
    return partner


def existing_profile(partner):
    return ProducerProfile.objects.filter(partner=partner).first() if partner else None


def profile_form_url(application):
    """URL du formulaire « portrait » : fiche existante, sinon formulaire d'ajout pré-rempli."""
    partner = application.partner
    profile = existing_profile(partner)
    if profile:
        return reverse("admin:produits_producerprofile_change", args=[profile.pk])
    params = {
        "name": application.organization,
        "region": application.region,
        "status": ProducerProfile.Status.PUBLISHED if application.accepts_publication else ProducerProfile.Status.DRAFT,
        "from_application": application.pk,
    }
    if partner:
        params["partner"] = partner.pk
    products = match_products(application.products_offered)
    if products:
        params["products"] = ",".join(str(p.pk) for p in products)
    return f"{reverse('admin:produits_producerprofile_add')}?{urlencode(params)}"
