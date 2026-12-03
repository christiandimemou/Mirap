"""
Actualités et communiqués (P10), médiathèque (P11), documents officiels (P12).
"""

import re

from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from core.models import Publishable, TimeStampedModel, unique_slugify
from core.validators import validate_pdf


def current_year():
    return timezone.localdate().year


class Article(Publishable):
    class Category(models.TextChoices):
        MARKETS = "marches", _("Marchés")
        SUPPLY = "approvisionnement", _("Approvisionnement")
        PARTNERSHIP = "partenariats", _("Partenariats")
        INSTITUTION = "institution", _("Institution")

    class Kind(models.TextChoices):
        NEWS = "actualite", _("Actualité")
        RELEASE = "communique", _("Communiqué officiel")

    kind = models.CharField(_("nature"), max_length=12, choices=Kind.choices, default=Kind.NEWS, db_index=True)
    category = models.CharField(_("catégorie"), max_length=20, choices=Category.choices)
    title = models.CharField(_("titre"), max_length=250)
    slug = models.SlugField(max_length=270, unique=True, blank=True)
    date = models.DateField(_("date"), default=timezone.localdate)
    image = models.ImageField(_("image"), upload_to="actualites/%Y/", blank=True)
    image_alt = models.CharField(_("texte alternatif de l'image"), max_length=200, blank=True)
    summary = models.CharField(_("résumé"), max_length=300, blank=True)
    body = models.TextField(_("texte"), help_text=_("HTML simple autorisé."))
    attachment = models.FileField(
        _("pièce jointe (PDF)"), upload_to="communiques/%Y/", blank=True, validators=[validate_pdf],
        help_text=_("Format PDF uniquement, 20 Mo maximum."),
    )
    is_urgent = models.BooleanField(
        _("urgent"), default=False,
        help_text=_("Communiqué urgent : publication le jour même, sans attendre la validation."),
    )

    class Meta:
        ordering = ["-date", "-pk"]
        verbose_name = _("actualité / communiqué")
        verbose_name_plural = _("actualités et communiqués")

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slugify(self, self.title)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("actualites:detail", args=[self.slug])


class OfficialDocument(Publishable):
    class Category(models.TextChoices):
        FOUNDING = "texte", _("Texte de création")
        BROCHURE = "plaquette", _("Plaquette de présentation")
        RELEASE = "communique", _("Communiqué")
        REPORT = "rapport", _("Rapport d'activité")
        OTHER = "autre", _("Autre")

    title = models.CharField(_("titre"), max_length=250)
    category = models.CharField(_("catégorie"), max_length=12, choices=Category.choices)
    year = models.PositiveSmallIntegerField(_("année"), default=current_year)
    file = models.FileField(
        _("fichier PDF"), upload_to="documents/%Y/", validators=[validate_pdf],
        help_text=_("Format PDF uniquement, 20 Mo maximum."),
    )
    description = models.TextField(_("description"), blank=True)

    class Meta:
        ordering = ["-year", "title"]
        verbose_name = _("document officiel")
        verbose_name_plural = _("documents officiels")

    def __str__(self):
        return self.title

    @property
    def size_label(self):
        try:
            size = self.file.size
        except (OSError, ValueError):
            return ""
        return f"{size / 1024 / 1024:.1f} Mo" if size > 1024 * 1024 else f"{size // 1024} Ko"


class Album(Publishable):
    """Album photo par événement (P11 — lot 2)."""

    title = models.CharField(_("titre"), max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    date = models.DateField(_("date"), default=timezone.localdate)
    description = models.TextField(_("description"), blank=True)
    cover = models.ImageField(_("couverture"), upload_to="albums/", blank=True)
    market = models.ForeignKey(
        "marches.Market", verbose_name=_("marché lié"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="albums",
    )

    class Meta:
        ordering = ["-date"]
        verbose_name = _("album photo")
        verbose_name_plural = _("albums photo")

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slugify(self, self.title)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("actualites:album", args=[self.slug])


class Photo(TimeStampedModel):
    album = models.ForeignKey(Album, on_delete=models.CASCADE, related_name="photos")
    image = models.ImageField(_("photo"), upload_to="albums/photos/%Y/")
    caption = models.CharField(_("légende"), max_length=200, blank=True)
    is_press = models.BooleanField(_("photo officielle HD (espace presse)"), default=False)
    order = models.PositiveSmallIntegerField(_("ordre"), default=0)

    class Meta:
        ordering = ["order", "pk"]
        verbose_name = _("photo")
        verbose_name_plural = _("photos")

    def __str__(self):
        return self.caption or f"Photo #{self.pk}"


class Video(Publishable):
    title = models.CharField(_("titre"), max_length=200)
    youtube_url = models.URLField(_("lien YouTube"))
    date = models.DateField(_("date"), default=timezone.localdate)

    class Meta:
        ordering = ["-date"]
        verbose_name = _("vidéo")
        verbose_name_plural = _("vidéos")

    def __str__(self):
        return self.title

    @property
    def youtube_id(self):
        match = re.search(r"(?:v=|youtu\.be/|embed/|shorts/)([\w-]{11})", self.youtube_url)
        return match.group(1) if match else ""


class FactCheck(Publishable):
    """« Vrai ou Faux » : la MIRAP dément ou confirme les rumeurs (pénuries, prix…)."""

    class Verdict(models.TextChoices):
        TRUE = "vrai", _("Vrai")
        FALSE = "faux", _("Faux")
        MISLEADING = "trompeur", _("Trompeur")

    claim = models.CharField(_("rumeur / affirmation"), max_length=250, help_text=_("Ex. : Pénurie de sucre à Douala cette semaine"))
    verdict = models.CharField(_("verdict"), max_length=10, choices=Verdict.choices)
    explanation = models.TextField(_("explication"))
    verified_at = models.DateTimeField(_("vérifié le"), default=timezone.now)
    article = models.ForeignKey(
        Article, verbose_name=_("communiqué lié"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="fact_checks",
    )

    class Meta:
        ordering = ["-verified_at"]
        verbose_name = _("vrai ou faux")
        verbose_name_plural = _("vrai ou faux")

    def __str__(self):
        return f"[{self.get_verdict_display()}] {self.claim}"
