"""
Modèles transverses : circuit de validation (07), paramètres du site,
bandeau d'alerte (F01), chiffres clés (F07), pages institutionnelles (P02),
FAQ (P13), pages réglementaires (P15), contact et signalement (P14).
"""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify
from django.utils.translation import gettext_lazy as _


# ---------------------------------------------------------------------------
# Outils communs
# ---------------------------------------------------------------------------
def unique_slugify(instance, value, slug_field="slug", max_length=200):
    """Génère un slug unique pour l'instance à partir de `value`."""
    base = slugify(value)[:max_length] or "element"
    slug = base
    model = instance.__class__
    i = 2
    while model.objects.filter(**{slug_field: slug}).exclude(pk=instance.pk).exists():
        suffix = f"-{i}"
        slug = f"{base[: max_length - len(suffix)]}{suffix}"
        i += 1
    return slug


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(_("créé le"), auto_now_add=True)
    updated_at = models.DateTimeField(_("modifié le"), auto_now=True)

    class Meta:
        abstract = True


# ---------------------------------------------------------------------------
# Circuit de validation (7.2) : Brouillon → En validation → Publié / Refusé
# ---------------------------------------------------------------------------
class PublishableQuerySet(models.QuerySet):
    def published(self):
        return self.filter(status=Publishable.Status.PUBLISHED)

    def pending(self):
        return self.filter(status=Publishable.Status.PENDING)


class Publishable(TimeStampedModel):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Brouillon")
        PENDING = "pending", _("En validation")
        PUBLISHED = "published", _("Publié")
        REJECTED = "rejected", _("Refusé")

    status = models.CharField(
        _("statut"), max_length=12, choices=Status.choices, default=Status.DRAFT, db_index=True
    )
    review_comment = models.TextField(_("commentaire du validateur"), blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name=_("auteur"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="+", editable=False,
    )
    submitted_at = models.DateTimeField(_("soumis le"), null=True, blank=True, editable=False)
    validated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name=_("validé par"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="+", editable=False,
    )
    published_at = models.DateTimeField(_("publié le"), null=True, blank=True, editable=False)

    objects = PublishableQuerySet.as_manager()

    class Meta:
        abstract = True

    @property
    def is_published(self):
        return self.status == self.Status.PUBLISHED

    def submit(self):
        self.status = self.Status.PENDING
        self.submitted_at = timezone.now()

    def approve(self, user):
        self.status = self.Status.PUBLISHED
        self.validated_by = user
        self.published_at = timezone.now()

    def reject(self, user, comment=""):
        self.status = self.Status.REJECTED
        self.validated_by = user
        if comment:
            self.review_comment = comment


# ---------------------------------------------------------------------------
# Paramètres généraux du site (singleton)
# ---------------------------------------------------------------------------
class SiteSettings(models.Model):
    site_name = models.CharField(_("nom du site"), max_length=120, default="MIRAP")
    tagline = models.CharField(
        _("signature"), max_length=255,
        default="Mission de Régulation des Approvisionnements des Produits de Grande Consommation",
    )
    address = models.TextField(_("adresse du siège"), blank=True)
    phone = models.CharField(_("téléphone"), max_length=50, blank=True)
    email = models.EmailField(_("e-mail de contact"), blank=True)
    opening_hours = models.CharField(_("horaires d'ouverture"), max_length=255, blank=True)
    facebook_url = models.URLField("Facebook", blank=True)
    youtube_url = models.URLField("YouTube", blank=True)
    whatsapp_channel_url = models.URLField(_("chaîne WhatsApp"), blank=True)
    latitude = models.DecimalField(_("latitude du siège"), max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(_("longitude du siège"), max_digits=9, decimal_places=6, null=True, blank=True)
    # F05 — Statistiques (Matomo recommandé, ou Google Analytics)
    analytics_code = models.TextField(
        _("code de mesure d'audience"), blank=True,
        help_text=_("Script Matomo ou Google Analytics inséré sur toutes les pages."),
    )
    meta_description = models.CharField(_("description SEO par défaut"), max_length=300, blank=True)

    class Meta:
        verbose_name = _("paramètres du site")
        verbose_name_plural = _("paramètres du site")

    def __str__(self):
        return str(_("Paramètres du site"))

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _created = cls.objects.get_or_create(pk=1)
        return obj

    @property
    def primary_phone(self):
        """Premier numéro de la liste (séparateurs acceptés : · , ;)."""
        import re

        return re.split(r"[·,;/]", self.phone)[0].strip() if self.phone else ""

    @property
    def primary_phone_tel(self):
        digits = "".join(c for c in self.primary_phone if c.isdigit())
        return f"+{digits}" if digits.startswith("237") else f"+237{digits}"


class Office(models.Model):
    """Siège et implantations (Yaoundé, Douala…) — P02 / P14."""

    name = models.CharField(_("nom"), max_length=150)
    city = models.CharField(_("ville"), max_length=100)
    address = models.TextField(_("adresse"), blank=True)
    phone = models.CharField(_("téléphone"), max_length=50, blank=True)
    email = models.EmailField(_("e-mail"), blank=True)
    opening_hours = models.CharField(_("horaires"), max_length=255, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    is_headquarters = models.BooleanField(_("siège"), default=False)
    order = models.PositiveSmallIntegerField(_("ordre"), default=0)

    class Meta:
        ordering = ["-is_headquarters", "order", "name"]
        verbose_name = _("implantation")
        verbose_name_plural = _("implantations")

    def __str__(self):
        return f"{self.name} ({self.city})"


# ---------------------------------------------------------------------------
# F01 — Bandeau d'alerte
# ---------------------------------------------------------------------------
class AlertQuerySet(models.QuerySet):
    def active(self):
        now = timezone.now()
        return (
            self.filter(is_active=True, start_at__lte=now)
            .filter(models.Q(end_at__isnull=True) | models.Q(end_at__gte=now))
        )


class Alert(TimeStampedModel):
    """Publication immédiate (urgence) : pas de circuit de validation,
    le validateur est informé par e-mail à l'enregistrement."""

    class Level(models.TextChoices):
        INFO = "info", _("Information")
        WARNING = "warning", _("Attention")
        CRITICAL = "critical", _("Urgent")

    message = models.CharField(_("message"), max_length=300)
    level = models.CharField(_("niveau"), max_length=10, choices=Level.choices, default=Level.WARNING)
    link = models.CharField(
        _("lien"), max_length=300, blank=True,
        help_text=_("Lien vers le communiqué (URL complète ou chemin, ex. /fr/actualites/…)."),
    )
    article = models.ForeignKey(
        "actualites.Article", verbose_name=_("communiqué lié"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="alerts",
    )
    start_at = models.DateTimeField(_("début d'affichage"), default=timezone.now)
    end_at = models.DateTimeField(_("fin d'affichage"), null=True, blank=True)
    is_active = models.BooleanField(_("active"), default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="+", editable=False,
    )

    objects = AlertQuerySet.as_manager()

    class Meta:
        ordering = ["-start_at"]
        verbose_name = _("alerte")
        verbose_name_plural = _("alertes")

    def __str__(self):
        return self.message

    def clean(self):
        if self.end_at and self.end_at < self.start_at:
            raise ValidationError(_("La fin d'affichage doit être postérieure au début."))

    def get_link(self):
        if self.article_id:
            return self.article.get_absolute_url()
        return self.link


# ---------------------------------------------------------------------------
# F07 — Chiffres clés
# ---------------------------------------------------------------------------
class KeyFigure(models.Model):
    """Chiffre clé affiché sur l'accueil et la page « La MIRAP » : saisi à la main
    ou calculé automatiquement à partir des données du site."""

    class Source(models.TextChoices):
        MANUAL = "manuel", _("Saisie manuelle (champ « valeur »)")
        TONNES = "ventes_tonnes", _("Ventes : tonnes vendues")
        QUANTITY = "ventes_quantite", _("Ventes : quantité vendue (unités)")
        REVENUE = "ventes_montant", _("Ventes : chiffre d'affaires (FCFA)")
        SALES_POINTS = "ventes_points", _("Ventes : points de vente actifs")
        MARKETS = "marches_organises", _("Marchés organisés (publiés)")
        CITIES = "villes_couvertes", _("Villes couvertes par les marchés")
        PARTNERS = "partenaires", _("Partenaires publiés dans l'annuaire")

    class Period(models.TextChoices):
        YEAR = "annee", _("Année en cours")
        LAST_12 = "12m", _("12 derniers mois")
        LAST_YEAR = "annee-1", _("Année dernière")
        ALL = "tout", _("Depuis le début")

    label = models.CharField(
        _("libellé"), max_length=100,
        help_text=_("« {annee} » est remplacé par l'année concernée. Ex. : marchés organisés en {annee}"),
    )
    source = models.CharField(_("source"), max_length=20, choices=Source.choices, default=Source.MANUAL)
    period = models.CharField(
        _("période"), max_length=10, choices=Period.choices, default=Period.YEAR,
        help_text=_("Période prise en compte pour un chiffre calculé (sans effet en saisie manuelle)."),
    )
    value = models.CharField(
        _("valeur"), max_length=30, blank=True,
        help_text=_("Pour la saisie manuelle. Ex. : 120, 15 000, 8+. Si renseignée, elle remplace aussi un chiffre calculé."),
    )
    unit = models.CharField(_("unité"), max_length=30, blank=True, help_text=_("Ex. : tonnes"))
    order = models.PositiveSmallIntegerField(_("ordre"), default=0)
    is_visible = models.BooleanField(_("visible"), default=True)
    updated_at = models.DateTimeField(_("modifié le"), auto_now=True)

    class Meta:
        ordering = ["order"]
        verbose_name = _("chiffre clé")
        verbose_name_plural = _("chiffres clés")

    def __str__(self):
        return f"{self.display_value} {self.display_label}"

    def clean(self):
        if self.source == self.Source.MANUAL and not self.value:
            raise ValidationError({"value": _("Indiquez la valeur, ou choisissez une source automatique.")})

    @property
    def is_automatic(self):
        return self.source != self.Source.MANUAL and not self.value

    @property
    def updated_marker(self):
        return int(self.updated_at.timestamp()) if self.updated_at else 0

    @property
    def computed_value(self):
        from .key_figures import cached_value

        return cached_value(self) if self.source != self.Source.MANUAL else None

    @property
    def display_value(self):
        """Valeur affichée : la saisie manuelle prime, sinon le calcul automatique."""
        if self.value or self.source == self.Source.MANUAL:
            return self.value
        from .key_figures import format_number

        return format_number(self.computed_value, self.source)

    @property
    def display_label(self):
        from .key_figures import period_year

        return (self.label or "").replace("{annee}", str(period_year(self.period)))


# ---------------------------------------------------------------------------
# P02 — La MIRAP / P15 — pages réglementaires
# ---------------------------------------------------------------------------
class Page(Publishable):
    """Page de contenu éditorial : présentation, gouvernance, mot de
    l'Administrateur, mentions légales, confidentialité…"""

    class Kind(models.TextChoices):
        INSTITUTION = "institution", _("La MIRAP")
        LEGAL = "legal", _("Page réglementaire")
        PARTNERS = "partners", _("Espace partenaires")

    kind = models.CharField(_("rubrique"), max_length=20, choices=Kind.choices, default=Kind.INSTITUTION)
    slug = models.SlugField(
        _("identifiant d'URL"), max_length=120, unique=True,
        help_text=_(
            "Identifiants réservés : presentation, gouvernance, mot-administrateur, "
            "mentions-legales, confidentialite, conditions-partenariat."
        ),
    )
    title = models.CharField(_("titre"), max_length=200)
    intro = models.TextField(_("chapeau"), blank=True)
    body = models.TextField(_("contenu"), help_text=_("HTML simple autorisé."))
    image = models.ImageField(_("image"), upload_to="pages/", blank=True)
    meta_description = models.CharField(_("description SEO"), max_length=300, blank=True)

    class Meta:
        ordering = ["kind", "title"]
        verbose_name = _("page")
        verbose_name_plural = _("pages")

    def __str__(self):
        return self.title


class Mission(models.Model):
    """Les cinq missions de la MIRAP (P02)."""

    title = models.CharField(_("titre"), max_length=200)
    description = models.TextField(_("description"))
    icon = models.CharField(_("icône"), max_length=50, blank=True, help_text=_("Nom d'icône (optionnel)."))
    image = models.ImageField(_("illustration"), upload_to="missions/", blank=True)
    link = models.CharField(_("lien vers la page correspondante"), max_length=200, blank=True)
    order = models.PositiveSmallIntegerField(_("ordre"), default=0)

    class Meta:
        ordering = ["order"]
        verbose_name = _("mission")
        verbose_name_plural = _("missions")

    def __str__(self):
        return self.title


class GovernanceMember(models.Model):
    name = models.CharField(_("nom"), max_length=150)
    position = models.CharField(_("fonction"), max_length=200)
    since = models.CharField(_("depuis"), max_length=20, blank=True)
    photo = models.ImageField(_("photo officielle"), upload_to="gouvernance/", blank=True)
    bio = models.TextField(_("biographie"), blank=True)
    order = models.PositiveSmallIntegerField(_("ordre"), default=0)

    class Meta:
        ordering = ["order"]
        verbose_name = _("membre de la gouvernance")
        verbose_name_plural = _("gouvernance")

    def __str__(self):
        return f"{self.name} — {self.position}"


# ---------------------------------------------------------------------------
# P13 — Questions fréquentes
# ---------------------------------------------------------------------------
class FAQ(Publishable):
    class Theme(models.TextChoices):
        MARKETS = "marches", _("Marchés et horaires")
        PRICES = "prix", _("Produits et prix")
        PARTNERSHIP = "partenariat", _("Partenariat")
        ROLE = "role", _("Rôle de la MIRAP")

    theme = models.CharField(_("thème"), max_length=20, choices=Theme.choices)
    question = models.CharField(_("question"), max_length=300)
    answer = models.TextField(_("réponse"))
    order = models.PositiveSmallIntegerField(_("ordre"), default=0)

    class Meta:
        ordering = ["theme", "order"]
        verbose_name = _("question fréquente")
        verbose_name_plural = _("questions fréquentes")

    def __str__(self):
        return self.question


# ---------------------------------------------------------------------------
# P14 — Contact et signalement
# ---------------------------------------------------------------------------
class ContactMessage(TimeStampedModel):
    class Subject(models.TextChoices):
        INFO = "info", _("Demande d'information")
        PARTNERSHIP = "partenariat", _("Partenariat")
        PRESS = "presse", _("Presse")
        REPORT = "signalement", _("Signalement (pénurie, hausse anormale de prix)")
        OTHER = "autre", _("Autre")

    class State(models.TextChoices):
        NEW = "new", _("Nouveau")
        IN_PROGRESS = "in_progress", _("En cours de traitement")
        CLOSED = "closed", _("Traité")

    subject = models.CharField(_("objet"), max_length=20, choices=Subject.choices)
    name = models.CharField(_("nom"), max_length=150)
    email = models.EmailField(_("e-mail"))
    phone = models.CharField(_("téléphone"), max_length=30, blank=True)
    message = models.TextField(_("message"))
    # Champs spécifiques au signalement
    report_product = models.CharField(_("produit concerné"), max_length=150, blank=True)
    report_city = models.CharField(_("ville"), max_length=100, blank=True)
    report_place = models.CharField(_("lieu"), max_length=200, blank=True)
    report_date = models.DateField(_("date constatée"), null=True, blank=True)
    report_photo = models.ImageField(_("photo"), upload_to="signalements/%Y/%m/", blank=True)
    consent = models.BooleanField(_("consentement au traitement des données"), default=False)
    state = models.CharField(_("traitement"), max_length=12, choices=State.choices, default=State.NEW)
    internal_notes = models.TextField(_("notes internes"), blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = _("message de contact")
        verbose_name_plural = _("messages de contact")

    def __str__(self):
        return f"[{self.get_subject_display()}] {self.name}"

    def get_absolute_url(self):
        return reverse("admin:core_contactmessage_change", args=[self.pk])
