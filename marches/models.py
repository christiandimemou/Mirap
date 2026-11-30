"""
Les Marchés MIRAP (section 03) : 4 types de marchés, une fiche marché unique
qui alimente l'accueil, « Nos marchés », la carte et le calendrier.
"""

from datetime import date

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from core.models import Publishable, PublishableQuerySet, TimeStampedModel, unique_slugify


def _fmt_hour(t):
    """time(8, 0) → « 8 h » ; time(8, 30) → « 8 h 30 »."""
    return f"{t.hour} h" + (f" {t.minute:02d}" if t.minute else "")


class City(models.Model):
    name = models.CharField(_("ville"), max_length=100, unique=True)
    slug = models.SlugField(max_length=110, unique=True, blank=True)
    region = models.CharField(_("région"), max_length=100, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name = _("ville")
        verbose_name_plural = _("villes")

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slugify(self, self.name)
        super().save(*args, **kwargs)


class MarketType(models.Model):
    """Marché périodique, témoin de vente, marché spécial, marché forain.
    Le type détermine le badge de couleur, les filtres et les pages."""

    class Code(models.TextChoices):
        PERIODIC = "periodique", _("Marché périodique")
        WITNESS = "temoin", _("Témoin de vente")
        SPECIAL = "special", _("Marché spécial")
        FAIR = "forain", _("Marché forain")

    code = models.CharField(_("code"), max_length=20, choices=Code.choices, unique=True)
    name = models.CharField(_("nom"), max_length=100)
    slug = models.SlugField(max_length=60, unique=True)
    description = models.TextField(_("description"), blank=True)
    opening_info = models.CharField(_("ouverture"), max_length=200, blank=True)
    color = models.CharField(_("couleur du badge"), max_length=7, default="#2E7D4F", help_text="#RRGGBB")
    image = models.ImageField(_("illustration"), upload_to="types-marches/", blank=True)
    order = models.PositiveSmallIntegerField(_("ordre"), default=0)

    class Meta:
        ordering = ["order"]
        verbose_name = _("type de marché")
        verbose_name_plural = _("types de marchés")

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("marches:type", args=[self.slug])

    @property
    def is_permanent(self):
        return self.code == self.Code.WITNESS

    @property
    def badge_text_color(self):
        """Texte anthracite sur fond clair (jaune), blanc sinon (charte : lisibilité)."""
        try:
            r, g, b = (int(self.color.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
        except ValueError:
            return "#FFFFFF"
        return "#2B2B2B" if (0.299 * r + 0.587 * g + 0.114 * b) > 160 else "#FFFFFF"


class MarketQuerySet(PublishableQuerySet):
    def current_and_upcoming(self, today=None):
        today = today or timezone.localdate()
        return self.filter(Q(end_date__gte=today) | Q(end_date__isnull=True))

    def ongoing(self, today=None):
        today = today or timezone.localdate()
        return self.filter(start_date__lte=today).filter(Q(end_date__gte=today) | Q(end_date__isnull=True))

    def upcoming(self, today=None):
        today = today or timezone.localdate()
        return self.filter(start_date__gt=today)

    def finished(self, today=None):
        today = today or timezone.localdate()
        return self.filter(end_date__lt=today)

    def overlapping(self, start, end):
        """Activités qui ont lieu (au moins un jour) entre start et end inclus."""
        return self.filter(start_date__lte=end).filter(Q(end_date__gte=start) | Q(end_date__isnull=True))


class Market(Publishable):
    """Fiche marché / activité — saisie une seule fois (règle de gestion 03)."""

    class State(models.TextChoices):
        UPCOMING = "a_venir", _("À venir")
        ONGOING = "en_cours", _("En cours")
        FINISHED = "termine", _("Terminé")

    title = models.CharField(_("titre"), max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    market_type = models.ForeignKey(
        MarketType, verbose_name=_("type de marché"), on_delete=models.PROTECT, related_name="markets"
    )
    city = models.ForeignKey(City, verbose_name=_("ville"), on_delete=models.PROTECT, related_name="markets")
    district = models.CharField(_("quartier"), max_length=120, blank=True)
    site = models.CharField(_("site"), max_length=200, help_text=_("Ex. : Esplanade du stade, carrefour…"))
    latitude = models.DecimalField(_("latitude"), max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(_("longitude"), max_digits=9, decimal_places=6, null=True, blank=True)
    start_date = models.DateField(_("date de début"))
    end_date = models.DateField(
        _("date de fin"), null=True, blank=True,
        help_text=_("Laisser vide pour un point de vente permanent (magasin-témoin)."),
    )
    opening_time = models.TimeField(_("heure d'ouverture"), null=True, blank=True)
    closing_time = models.TimeField(_("heure de fermeture"), null=True, blank=True)
    hours_note = models.CharField(_("précision sur les horaires"), max_length=200, blank=True)
    recurrence = models.CharField(
        _("récurrence"), max_length=120, blank=True,
        help_text=_("Ex. : Chaque samedi. Remplace l'affichage des dates sur les cartes."),
    )
    products = models.ManyToManyField(
        "produits.Product", verbose_name=_("produits disponibles"), blank=True, related_name="markets"
    )
    description = models.TextField(_("description"), blank=True)
    access_info = models.TextField(_("plan d'accès / indications"), blank=True)
    cover = models.ImageField(_("photo principale"), upload_to="marches/%Y/", blank=True)
    is_featured = models.BooleanField(
        _("mettre en avant"), default=False, help_text=_("Prioritaire dans le bloc « Prochain Marché MIRAP »."),
    )

    objects = MarketQuerySet.as_manager()

    class Meta:
        ordering = ["start_date", "title"]
        verbose_name = _("marché / activité")
        verbose_name_plural = _("marchés / activités")
        indexes = [models.Index(fields=["start_date", "end_date"])]

    def __str__(self):
        return self.title

    def clean(self):
        if self.end_date and self.end_date < self.start_date:
            raise ValidationError({"end_date": _("La date de fin doit être postérieure à la date de début.")})

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slugify(self, f"{self.title}-{self.city}-{self.start_date:%Y-%m}")
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("marches:detail", args=[self.slug])

    # --- Statut automatique (règle de gestion 03) -------------------------
    def get_state(self, today=None):
        today = today or timezone.localdate()
        if self.start_date > today:
            return self.State.UPCOMING
        if self.end_date is None or self.end_date >= today:
            return self.State.ONGOING
        return self.State.FINISHED

    @property
    def state(self):
        return self.get_state()

    @property
    def state_label(self):
        return self.State(self.state).label

    @property
    def has_coordinates(self):
        return self.latitude is not None and self.longitude is not None

    @property
    def location_label(self):
        parts = [self.site, self.district, self.city.name]
        return ", ".join(p for p in parts if p)

    @property
    def hours_label(self):
        if self.opening_time and self.closing_time:
            return f"{_fmt_hour(self.opening_time)} – {_fmt_hour(self.closing_time)}"
        return self.hours_note

    def occurs_on(self, day: date):
        return self.start_date <= day and (self.end_date is None or self.end_date >= day)

    def directions_url(self):
        if self.has_coordinates:
            return f"https://www.google.com/maps/dir/?api=1&destination={self.latitude},{self.longitude}"
        return f"https://www.google.com/maps/search/?api=1&query={self.location_label}"

    def to_event_dict(self, request=None):
        """Représentation JSON commune au calendrier et à la carte."""
        url = self.get_absolute_url()
        return {
            "id": self.pk,
            "title": self.title,
            "url": request.build_absolute_uri(url) if request else url,
            "type": self.market_type.code,
            "type_label": str(self.market_type),
            "color": self.market_type.color,
            "city": self.city.name,
            "location": self.location_label,
            "start": self.start_date.isoformat(),
            "end": self.end_date.isoformat() if self.end_date else None,
            "hours": self.hours_label,
            "recurrence": self.recurrence,
            "state": self.state,
            "state_label": str(self.state_label),
            "products": [str(p) for p in self.products.all()],
            "lat": float(self.latitude) if self.latitude is not None else None,
            "lng": float(self.longitude) if self.longitude is not None else None,
            "directions": self.directions_url(),
        }


class MarketPhoto(TimeStampedModel):
    market = models.ForeignKey(Market, on_delete=models.CASCADE, related_name="photos")
    image = models.ImageField(_("photo"), upload_to="marches/photos/%Y/")
    caption = models.CharField(_("légende"), max_length=200, blank=True)
    order = models.PositiveSmallIntegerField(_("ordre"), default=0)

    class Meta:
        ordering = ["order"]
        verbose_name = _("photo")
        verbose_name_plural = _("photos")

    def __str__(self):
        return self.caption or f"Photo #{self.pk}"
