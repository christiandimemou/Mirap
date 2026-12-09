"""
Produits et prix (P04) et produits du terroir (P07).
Les prix ne sont publiés qu'après validation de la direction (07).
"""

from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from core.models import Publishable, TimeStampedModel, unique_slugify


class ProductCategory(models.Model):
    name = models.CharField(_("nom"), max_length=100)
    slug = models.SlugField(max_length=110, unique=True, blank=True)
    order = models.PositiveSmallIntegerField(_("ordre"), default=0)

    class Meta:
        ordering = ["order", "name"]
        verbose_name = _("catégorie de produits")
        verbose_name_plural = _("catégories de produits")

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slugify(self, self.name)
        super().save(*args, **kwargs)


class Product(TimeStampedModel):
    name = models.CharField(_("nom"), max_length=150)
    slug = models.SlugField(max_length=170, unique=True, blank=True)
    category = models.ForeignKey(
        ProductCategory, verbose_name=_("catégorie"), on_delete=models.PROTECT, related_name="products"
    )
    image = models.ImageField(_("image"), upload_to="produits/", blank=True)
    packaging = models.CharField(_("conditionnement"), max_length=100, help_text=_("Ex. : sac de 25 kg, bidon de 5 L"))
    description = models.TextField(_("description"), blank=True)
    is_active = models.BooleanField(_("actif"), default=True)
    order = models.PositiveSmallIntegerField(_("ordre d'affichage"), default=0)
    weight_kg = models.DecimalField(
        _("poids d'une unité (kg)"), max_digits=8, decimal_places=2, null=True, blank=True,
        help_text=_("Ex. : 25 pour un sac de 25 kg. Sert au calcul des tonnes vendues dans les statistiques."),
    )
    # --- Produit du terroir (P07) ------------------------------------------
    is_local = models.BooleanField(_("produit du terroir"), default=False)
    origin_region = models.CharField(_("région d'origine"), max_length=120, blank=True)
    seasonality = models.CharField(_("saisonnalité"), max_length=200, blank=True)
    sales_points = models.TextField(_("points de vente"), blank=True)

    class Meta:
        ordering = ["order", "name"]
        verbose_name = _("produit")
        verbose_name_plural = _("produits")

    def __str__(self):
        return f"{self.name} ({self.packaging})" if self.packaging else self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slugify(self, f"{self.name}-{self.packaging}")
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("produits:detail", args=[self.slug])

    def current_prices(self):
        """Dernier prix publié pour chaque couple (type de marché, ville)."""
        latest = {}
        for price in self.prices.published().select_related("market_type", "city").order_by("-effective_date", "-pk"):
            key = (price.market_type_id, price.city_id)
            if key not in latest:
                latest[key] = price
        return list(latest.values())


class Price(Publishable):
    """Prix MIRAP d'un produit, pour un type de marché et une ville donnés.
    Chaque mise à jour crée une nouvelle ligne : l'historique sert à la courbe."""

    product = models.ForeignKey(Product, verbose_name=_("produit"), on_delete=models.CASCADE, related_name="prices")
    amount = models.PositiveIntegerField(_("prix MIRAP (FCFA)"))
    market_price = models.PositiveIntegerField(
        _("prix du marché (FCFA)"), null=True, blank=True,
        help_text=_("Prix moyen constaté hors MIRAP, pour afficher l'économie réalisée."),
    )
    market_type = models.ForeignKey(
        "marches.MarketType", verbose_name=_("type de marché"), on_delete=models.PROTECT, related_name="prices"
    )
    city = models.ForeignKey(
        "marches.City", verbose_name=_("ville"), on_delete=models.PROTECT, related_name="prices",
        null=True, blank=True, help_text=_("Laisser vide si le prix s'applique à toutes les villes."),
    )
    effective_date = models.DateField(_("date de mise à jour"))
    note = models.CharField(_("remarque"), max_length=200, blank=True)

    class Meta:
        ordering = ["-effective_date", "product__name"]
        verbose_name = _("prix")
        verbose_name_plural = _("prix")
        indexes = [models.Index(fields=["product", "market_type", "city", "-effective_date"])]

    def __str__(self):
        return f"{self.product} — {self.amount} FCFA ({self.effective_date:%d/%m/%Y})"

    @property
    def savings(self):
        if self.market_price and self.market_price > self.amount:
            return self.market_price - self.amount
        return 0


class ProducerProfile(Publishable):
    """Portraits de producteurs et coopératives (P07)."""

    name = models.CharField(_("nom"), max_length=150)
    slug = models.SlugField(max_length=170, unique=True, blank=True)
    region = models.CharField(_("région"), max_length=120, blank=True)
    photo = models.ImageField(_("photo"), upload_to="producteurs/", blank=True,
                              help_text=_("Photo du producteur, de la coopérative ou de l'activité (format paysage conseillé)."))
    story = models.TextField(_("portrait"), help_text=_("Présentation : activité, histoire, savoir-faire, zone de production…"))
    products = models.ManyToManyField(Product, verbose_name=_("produits"), blank=True, related_name="producers")
    partner = models.ForeignKey(
        "partenaires.Partner", verbose_name=_("partenaire lié"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="profiles",
    )

    class Meta:
        ordering = ["name"]
        verbose_name = _("portrait de producteur")
        verbose_name_plural = _("portraits de producteurs")

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slugify(self, self.name)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("partenaires:portrait", args=[self.slug])


class Recipe(Publishable):
    """Idées de recettes mettant en valeur les produits locaux (P07)."""

    title = models.CharField(_("titre"), max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    image = models.ImageField(_("image"), upload_to="recettes/", blank=True)
    ingredients = models.TextField(_("ingrédients"), help_text=_("Un ingrédient par ligne."))
    steps = models.TextField(_("préparation"))
    products = models.ManyToManyField(Product, verbose_name=_("produits du terroir"), blank=True, related_name="recipes")

    class Meta:
        ordering = ["title"]
        verbose_name = _("recette")
        verbose_name_plural = _("recettes")

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slugify(self, self.title)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("produits:recipe", args=[self.slug])

    def ingredient_list(self):
        return [line.strip() for line in self.ingredients.splitlines() if line.strip()]



class Sale(TimeStampedModel):
    """Vente enregistrée sur un site MIRAP (marché, magasin-témoin) : base des statistiques.
    Une ligne = un produit vendu un jour donné sur un site (quantité cumulée de la journée)."""

    date = models.DateField(_("date de vente"), default=timezone.localdate, db_index=True)
    product = models.ForeignKey(Product, verbose_name=_("produit"), on_delete=models.PROTECT, related_name="sales")
    market = models.ForeignKey(
        "marches.Market", verbose_name=_("marché / point de vente"), null=True, blank=True,
        on_delete=models.SET_NULL, related_name="sales",
    )
    city = models.ForeignKey(
        "marches.City", verbose_name=_("ville"), null=True, blank=True, on_delete=models.PROTECT, related_name="sales",
        help_text=_("Renseignée automatiquement à partir du marché."),
    )
    market_type = models.ForeignKey(
        "marches.MarketType", verbose_name=_("type de marché"), null=True, blank=True,
        on_delete=models.PROTECT, related_name="sales", help_text=_("Renseigné automatiquement à partir du marché."),
    )
    quantity = models.DecimalField(
        _("quantité vendue"), max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))],
        help_text=_("Nombre d'unités vendues (sacs, bidons, cartons…) selon le conditionnement du produit."),
    )
    unit_price = models.PositiveIntegerField(
        _("prix unitaire (FCFA)"), null=True, blank=True,
        help_text=_("Laisser vide pour reprendre le dernier prix MIRAP publié pour ce produit."),
    )
    amount = models.PositiveBigIntegerField(_("montant (FCFA)"), default=0, editable=False)
    note = models.CharField(_("remarque"), max_length=200, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+", editable=False,
    )

    class Meta:
        ordering = ["-date", "product__order"]
        verbose_name = _("vente")
        verbose_name_plural = _("ventes")
        indexes = [models.Index(fields=["product", "date"])]

    def __str__(self):
        return f"{self.date:%d/%m/%Y} — {self.product} × {self.quantity}"

    def reference_price(self):
        """Dernier prix MIRAP publié à la date de la vente, du plus précis au plus général :
        même type de marché et même ville → même type → même ville → tout prix du produit."""
        prices = self.product.prices.published().order_by("-effective_date", "-pk")
        same_city = Q(city_id=self.city_id) | Q(city__isnull=True) if self.city_id else Q()
        candidates = []
        if self.market_type_id:
            candidates += [prices.filter(same_city, market_type_id=self.market_type_id),
                           prices.filter(market_type_id=self.market_type_id)]
        candidates += [prices.filter(same_city), prices]
        for qs in candidates:
            price = qs.filter(effective_date__lte=self.date).first() or qs.first()
            if price:
                return price.amount
        return None

    def save(self, *args, **kwargs):
        if self.market_id:
            self.city_id = self.city_id or self.market.city_id
            self.market_type_id = self.market_type_id or self.market.market_type_id
        if self.unit_price is None:
            self.unit_price = self.reference_price()
        self.amount = int(round(self.quantity * (self.unit_price or 0)))
        super().save(*args, **kwargs)

    @property
    def weight_kg(self):
        return self.quantity * self.product.weight_kg if self.product.weight_kg else None
