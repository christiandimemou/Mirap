"""
Espace partenaires (P08) et appels d'offres (P09).
"""

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from core.models import Publishable, TimeStampedModel, unique_slugify
from core.validators import validate_pdf


class PartnerCategory(models.TextChoices):
    PRODUCER = "producteur", _("Producteur")
    COOPERATIVE = "cooperative", _("Coopérative / GIC")
    PROCESSOR = "transformateur", _("Transformateur")
    IMPORTER = "importateur", _("Importateur")
    DISTRIBUTOR = "distributeur", _("Distributeur")
    INSTITUTION = "institution", _("Partenaire institutionnel")


class Partner(Publishable):
    """Annuaire des partenaires validés — publié uniquement avec leur accord."""

    name = models.CharField(_("nom ou raison sociale"), max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    category = models.CharField(_("catégorie"), max_length=20, choices=PartnerCategory.choices)
    region = models.CharField(_("région"), max_length=120, blank=True)
    products = models.ManyToManyField(
        "produits.Product", verbose_name=_("produits fournis"), blank=True, related_name="partners"
    )
    products_text = models.CharField(
        _("autres produits"), max_length=300, blank=True, help_text=_("Produits non référencés dans le catalogue.")
    )
    logo = models.ImageField(_("logo"), upload_to="partenaires/", blank=True)
    description = models.TextField(
        _("présentation"), blank=True,
        help_text=_("Texte affiché sur la fiche publique du partenaire (distinct du portrait du producteur)."),
    )
    phone = models.CharField(_("téléphone"), max_length=30, blank=True)
    email = models.EmailField(_("e-mail"), blank=True)
    website = models.URLField(_("site web"), blank=True)
    publication_consent = models.BooleanField(
        _("accord de publication"), default=False,
        help_text=_("Le partenaire a donné son accord pour apparaître dans l'annuaire."),
    )
    show_on_home = models.BooleanField(_("logo sur l'accueil"), default=True)
    order = models.PositiveSmallIntegerField(_("ordre"), default=0)

    class Meta:
        ordering = ["order", "name"]
        verbose_name = _("partenaire")
        verbose_name_plural = _("partenaires")

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slugify(self, self.name)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("partenaires:partner_detail", args=[self.slug])

    @classmethod
    def directory(cls):
        return cls.objects.published().filter(publication_consent=True)

    @property
    def public_profile(self):
        """Portrait publié du partenaire (utilise le prefetch « profiles » si présent)."""
        return next((p for p in self.profiles.all() if p.is_published), None)


class PartnerApplication(TimeStampedModel):
    """Candidature reçue via la fiche d'inscription (P08)."""

    class State(models.TextChoices):
        RECEIVED = "recue", _("Reçue")
        REVIEW = "etude", _("En étude")
        ACCEPTED = "acceptee", _("Acceptée")
        REFUSED = "refusee", _("Refusée")

    # Identification
    partner_type = models.CharField(_("type de partenaire"), max_length=20, choices=PartnerCategory.choices)
    organization = models.CharField(_("nom ou raison sociale"), max_length=200)
    contact_name = models.CharField(_("nom du responsable"), max_length=150)
    # Coordonnées
    phone = models.CharField(_("téléphone (WhatsApp)"), max_length=30)
    email = models.EmailField(_("e-mail"))
    region = models.CharField(_("région"), max_length=120)
    department = models.CharField(_("département"), max_length=120)
    locality = models.CharField(_("localité"), max_length=120)
    # Offre
    products_offered = models.TextField(_("produits proposés"))
    monthly_capacity = models.CharField(_("volumes ou capacité mensuelle"), max_length=200)
    seasonality = models.CharField(_("saisonnalité"), max_length=200, blank=True)
    # Consentement
    accepts_terms = models.BooleanField(_("accepte les conditions"), default=False)
    accepts_data_processing = models.BooleanField(_("accepte le traitement des données"), default=False)
    accepts_publication = models.BooleanField(_("accepte d'apparaître dans l'annuaire"), default=False)
    # Traitement
    state = models.CharField(_("statut"), max_length=10, choices=State.choices, default=State.RECEIVED, db_index=True)
    internal_comments = models.TextField(_("commentaires internes"), blank=True)
    handled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name=_("traité par"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="+",
    )
    decision_notified_at = models.DateTimeField(_("décision notifiée le"), null=True, blank=True)
    partner = models.OneToOneField(
        Partner, verbose_name=_("fiche annuaire"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="application",
    )

    class Meta:
        ordering = ["-created_at"]
        verbose_name = _("candidature partenaire")
        verbose_name_plural = _("candidatures partenaires")

    def __str__(self):
        return f"{self.organization} ({self.get_state_display()})"

    @property
    def reference(self):
        return f"CAND-{self.created_at:%Y}-{self.pk:05d}"


def application_upload_to(instance, filename):
    return f"candidatures/{timezone.now():%Y/%m}/{instance.application_id}/{filename}"


class ApplicationAttachment(models.Model):
    """Justificatifs (PDF ou image, 5 Mo maximum). Stockés hors listing public."""

    application = models.ForeignKey(PartnerApplication, on_delete=models.CASCADE, related_name="attachments")
    file = models.FileField(_("fichier"), upload_to=application_upload_to)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("justificatif")
        verbose_name_plural = _("justificatifs")

    def __str__(self):
        return self.file.name.rsplit("/", 1)[-1]


# ---------------------------------------------------------------------------
# P09 — Appels d'offres et avis
# ---------------------------------------------------------------------------
class Tender(Publishable):
    class State(models.TextChoices):
        OPEN = "ouvert", _("Ouvert")
        CLOSED = "clos", _("Clos")
        AWARDED = "attribue", _("Attribué")

    title = models.CharField(_("objet"), max_length=300)
    slug = models.SlugField(max_length=320, unique=True, blank=True)
    reference = models.CharField(_("référence"), max_length=80, unique=True)
    publication_date = models.DateField(_("date de publication"), default=timezone.localdate)
    deadline = models.DateTimeField(_("date limite"))
    description = models.TextField(_("description"), blank=True)
    awarded = models.BooleanField(_("attribué"), default=False)

    class Meta:
        ordering = ["-publication_date"]
        verbose_name = _("appel d'offres / avis")
        verbose_name_plural = _("appels d'offres et avis")

    def __str__(self):
        return f"{self.reference} — {self.title}"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slugify(self, f"{self.reference}-{self.title}")
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("partenaires:tender_detail", args=[self.slug])

    @property
    def state(self):
        if self.awarded:
            return self.State.AWARDED
        return self.State.OPEN if self.deadline >= timezone.now() else self.State.CLOSED

    @property
    def state_label(self):
        return self.State(self.state).label


class TenderDocument(models.Model):
    class Kind(models.TextChoices):
        FILE = "dossier", _("Dossier")
        ADDENDUM = "additif", _("Additif")
        RESULT = "resultat", _("Résultats")

    tender = models.ForeignKey(Tender, on_delete=models.CASCADE, related_name="documents")
    kind = models.CharField(_("nature"), max_length=10, choices=Kind.choices, default=Kind.FILE)
    title = models.CharField(_("intitulé"), max_length=200)
    file = models.FileField(
        _("fichier PDF"), upload_to="appels-offres/%Y/", validators=[validate_pdf],
        help_text=_("Format PDF uniquement, 20 Mo maximum."),
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["uploaded_at"]
        verbose_name = _("document")
        verbose_name_plural = _("documents")

    def __str__(self):
        return self.title
