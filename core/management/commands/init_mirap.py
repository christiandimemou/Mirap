"""
Initialise le site MIRAP :
  python manage.py init_mirap          # rôles + données de référence
  python manage.py init_mirap --demo   # + données de démonstration (marchés, prix, actualités)
"""

from datetime import timedelta

from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from core import roles
from core.models import FAQ, GovernanceMember, KeyFigure, Mission, Office, Page, SiteSettings
from marches.models import MarketType

CONTENT_APPS = ["core", "marches", "produits", "partenaires", "actualites"]

MARKET_TYPES = [
    ("periodique", "Marché périodique", "Periodic market", "#2CA241",
     "Site de vente ouvert à intervalles réguliers, notamment en fin de mois pour accompagner les ménages et les fonctionnaires.",
     "Périodique, selon le calendrier publié"),
    ("temoin", "Témoin de vente", "Reference store", "#17602A",
     "Point de vente permanent de produits, notamment locaux, mis en place en concertation avec les opérateurs économiques.",
     "Tous les jours"),
    ("special", "Marché spécial", "Special market", "#E43E32",
     "Marché organisé à l'occasion des fêtes religieuses et civiles et des périodes clés (rentrée scolaire, fin d'année).",
     "Ponctuel, aux dates des événements"),
    ("forain", "Marché forain", "Neighbourhood fair", "#FBD53A",
     "Marché installé par quartier dans une ville, sous forme de kermesse des producteurs.",
     "Tout au long de l'année"),
]

MISSIONS = [
    ("Acheter au meilleur prix", "Acheter, sur instruction du Président de la République, des produits de grande consommation au meilleur prix pour constituer des stocks de sécurité, directement ou par prestataire."),
    ("Constituer des stocks de sécurité", "Constituer des stocks de sécurité pour éviter les pénuries."),
    ("Magasins-témoins", "Mettre en place des magasins-témoins de vente de produits de grande consommation, en concertation avec les opérateurs économiques."),
    ("Marchés MIRAP", "Animer les marchés périodiques et les marchés forains : les « Marchés MIRAP »."),
    ("Produits du terroir", "Promouvoir la consommation des produits du terroir."),
]

FAQS = [
    ("marches", "Où a lieu le prochain marché ?", "Consultez la page d'accueil ou le calendrier des activités : chaque marché y est publié avec son lieu, ses dates et ses horaires."),
    ("prix", "La MIRAP fixe-t-elle les prix ?", "Non. La MIRAP ne fixe pas les prix du marché : les prix publiés sont ceux pratiqués sur les sites MIRAP."),
    ("partenariat", "Comment devenir partenaire ?", "Consultez la page « Devenir partenaire » puis remplissez la fiche d'inscription en ligne avec vos justificatifs."),
    ("role", "La MIRAP vend-elle en permanence ?", "Non. La MIRAP organise des marchés à des dates précises et anime des magasins-témoins ; elle régule l'approvisionnement du marché."),
]

PAGES = [
    ("presentation", "institution", "Présentation", "Établissement public créé en 2011, la MIRAP est une structure d'alerte, d'achat, d'importation et de stockage des produits de grande consommation."),
    ("gouvernance", "institution", "Gouvernance et organisation", "La MIRAP est placée sous la tutelle technique du ministère en charge du Commerce et sous la tutelle financière du ministère des Finances."),
    ("mot-administrateur", "institution", "Mot de l'Administrateur", "Texte à fournir par le service de communication."),
    ("conditions-partenariat", "partners", "Devenir partenaire", "Avantages, engagements et conditions à remplir — à arrêter par la MIRAP."),
    ("mentions-legales", "legal", "Mentions légales", "Éditeur : MIRAP. Hébergement : à compléter."),
    ("conditions-utilisation", "legal", "Conditions d'utilisation", "Conditions d'utilisation du site : à compléter."),
    ("confidentialite", "legal", "Politique de confidentialité et de gestion des cookies", "Données collectées, finalités, durées de conservation et droits des personnes : à compléter."),
]


class Command(BaseCommand):
    help = "Crée les rôles, les types de marchés et les contenus de référence de la MIRAP."

    def add_arguments(self, parser):
        parser.add_argument("--demo", action="store_true", help="Ajoute des données de démonstration.")
        parser.add_argument("--demo-ventes", action="store_true",
                            help="Génère 18 mois de ventes fictives (remarque « démo ») pour tester les statistiques.")
        parser.add_argument("--supprimer-demo-ventes", action="store_true",
                            help="Supprime toutes les ventes fictives (remarque « démo »).")
        parser.add_argument("--legal", action="store_true",
                            help="Remplace le texte des pages réglementaires par celui des maquettes (core/legal_content.py).")

    @transaction.atomic
    def handle(self, *args, **opts):
        self.create_roles()
        self.create_reference()
        if opts["demo"]:
            self.create_demo()
        fill_english()
        self.stdout.write("  Versions anglaises : OK")
        if opts["supprimer_demo_ventes"]:
            from produits.models import Sale
            n, _ = Sale.objects.filter(note=DEMO_SALE_NOTE).delete()
            self.stdout.write(f"  Ventes de démonstration supprimées : {n}")
        if opts["demo_ventes"]:
            self.stdout.write(f"  Ventes de démonstration créées : {create_demo_sales()}")
        apply_legal_content(overwrite=opts["legal"])
        self.stdout.write("  Pages réglementaires : OK" + (" (textes remplacés)" if opts["legal"] else ""))
        self.stdout.write(self.style.SUCCESS("Initialisation MIRAP terminée."))

    # --- 7.1 Rôles et droits ---------------------------------------------
    def create_roles(self):
        content_perms = Permission.objects.filter(content_type__app_label__in=CONTENT_APPS)
        editor, _ = Group.objects.get_or_create(name=roles.EDITOR)
        editor.permissions.set(
            content_perms.filter(codename__regex=r"^(add|change|view)_")
            .exclude(content_type__model__in=["sitesettings", "partnerapplication"])
        )
        validator, _ = Group.objects.get_or_create(name=roles.VALIDATOR)
        validator.permissions.set(
            content_perms.exclude(content_type__model="sitesettings")
            | Permission.objects.filter(content_type__app_label="admin", codename="view_logentry")
        )
        tech, _ = Group.objects.get_or_create(name=roles.TECH_ADMIN)
        tech.permissions.set(
            Permission.objects.filter(content_type__app_label__in=["auth", "admin"])
            | content_perms.filter(content_type__model__in=["sitesettings", "office", "city", "markettype"])
        )
        self.stdout.write("  Rôles : Éditeur, Validateur, Administrateur technique")

    # --- Données de référence --------------------------------------------
    def create_reference(self):
        site = SiteSettings.load()
        if not site.address:
            site.address_fr = "BP 13 712 Yaoundé — Cameroun"
            site.phone = "(237) 699 71 28 75 · 670 08 00 35 · 620 25 16 09"
            site.email = "mirap_cm@yahoo.fr"
            site.save()
        for i, (code, fr, en, color, desc, opening) in enumerate(MARKET_TYPES):
            MarketType.objects.update_or_create(code=code, defaults={
                "name_fr": fr, "name_en": en, "slug": code, "color": color,
                "description_fr": desc, "opening_info_fr": opening, "order": i,
            })
        for i, (title, desc) in enumerate(MISSIONS):
            Mission.objects.get_or_create(order=i, defaults={"title_fr": title, "description_fr": desc})
        GovernanceMember.objects.get_or_create(name="M. Cyprien BAMZOK NTOL", defaults={"position_fr": "Administrateur", "since": "2011", "order": 0})
        GovernanceMember.objects.get_or_create(name="M. Séraphin Magloire FOUDA", defaults={"position_fr": "Président du Comité de gestion", "since": "2011", "order": 1})
        Office.objects.get_or_create(city="Yaoundé", defaults={"name_fr": "Siège — Yaoundé", "is_headquarters": True})
        Office.objects.get_or_create(city="Douala", defaults={"name_fr": "Implantation de Douala", "order": 1})
        # Chiffres clés calculés automatiquement (modifiables dans l'admin)
        for i, (label, source, period) in enumerate([
            ("marchés organisés en {annee}", "marches_organises", "annee"),
            ("villes couvertes", "villes_couvertes", "annee"),
            ("tonnes de produits vendues en {annee}", "ventes_tonnes", "annee"),
            ("partenaires producteurs", "partenaires", "tout"),
        ]):
            fig, created = KeyFigure.objects.get_or_create(order=i, defaults={"label_fr": label, "source": source, "period": period})
            if not created and fig.source == KeyFigure.Source.MANUAL and fig.value in ("", "000"):
                fig.label_fr, fig.source, fig.period, fig.value = label, source, period, ""
                fig.save()
        for theme, q, a in FAQS:
            FAQ.objects.get_or_create(question_fr=q, defaults={"theme": theme, "answer_fr": a, "status": FAQ.Status.PUBLISHED})
        for slug, kind, title, body in PAGES:
            Page.objects.get_or_create(slug=slug, defaults={
                "kind": kind, "title_fr": title, "body_fr": f"<p>{body}</p>", "status": Page.Status.PUBLISHED,
            })
        self.stdout.write("  Types de marchés, missions, gouvernance, FAQ, pages : OK")

    # --- Démonstration ----------------------------------------------------
    def create_demo(self):
        from actualites.models import Article
        from marches.models import City, Market
        from produits.models import Price, Product, ProductCategory

        today = timezone.localdate()
        pub = Market.Status.PUBLISHED
        yde, _ = City.objects.get_or_create(name="Yaoundé", defaults={"region": "Centre", "latitude": 3.848, "longitude": 11.502})
        dla, _ = City.objects.get_or_create(name="Douala", defaults={"region": "Littoral", "latitude": 4.051, "longitude": 9.768})
        types = {t.code: t for t in MarketType.objects.all()}

        food, _ = ProductCategory.objects.get_or_create(name_fr="Produits alimentaires", defaults={"order": 0})
        hygiene, _ = ProductCategory.objects.get_or_create(name_fr="Hygiène", defaults={"order": 1})
        products = {}
        for i, (name, pack, cat, price) in enumerate([
            ("Riz", "Sac de 25 kg", food, 15500), ("Huile végétale", "Bidon de 5 L", food, 6500),
            ("Sucre", "Sac de 5 kg", food, 4000), ("Farine", "Sac de 25 kg", food, 13500),
            ("Poisson", "Carton de 10 kg", food, 9000), ("Savon", "Carton de 24", hygiene, 7200),
        ]):
            p, _ = Product.objects.get_or_create(name_fr=name, defaults={"packaging_fr": pack, "category": cat, "order": i})
            products[name] = p
            for days_ago, delta in ((60, 500), (30, 250), (0, 0)):
                Price.objects.get_or_create(
                    product=p, market_type=types["periodique"], city=yde, effective_date=today - timedelta(days=days_ago),
                    defaults={"amount": price + delta, "market_price": int((price + delta) * 1.15) // 100 * 100, "status": pub},
                )

        def market(title, code, city, site, district, lat, lng, start, end, recurrence=""):
            m, _ = Market.objects.get_or_create(title_fr=title, defaults={"recurrence_fr": recurrence,
                "market_type": types[code], "city": city, "site": site, "district": district,
                "latitude": lat, "longitude": lng, "start_date": start, "end_date": end,
                "hours_note_fr": "8 h – 18 h", "status": pub,
            })
            m.products.set(products.values())

        market("Marché de fin de mois — Mvog-Mbi", "periodique", yde, "Esplanade du marché", "Mvog-Mbi", 3.854, 11.522, today + timedelta(days=3), today + timedelta(days=6))
        market("Marché forain de Bonabéri", "forain", dla, "Place des fêtes", "Bonabéri", 4.073, 9.672, today - timedelta(days=1), today + timedelta(days=1), "Chaque samedi")
        market("Marché spécial de fin d'année", "special", yde, "Boulevard du 20 Mai", "Centre-ville", 3.866, 11.516, today + timedelta(days=15), today + timedelta(days=20))
        market("Magasin-témoin d'Akwa", "temoin", dla, "Rue Joss", "Akwa", 4.047, 9.700, today - timedelta(days=90), None)

        Article.objects.get_or_create(title_fr="Lancement du site web officiel de la MIRAP", defaults={
            "category": "institution", "summary_fr": "Le site devient la source officielle d'information sur les marchés MIRAP.",
            "body_fr": "<p>Contenu de démonstration.</p>", "status": pub,
        })
        from actualites.models import FactCheck

        FactCheck.objects.get_or_create(claim_fr="« Pénurie de sucre à Douala cette semaine »", defaults={
            "verdict": FactCheck.Verdict.FALSE, "status": pub,
            "explanation_fr": "Les stocks de sécurité sont suffisants et les magasins-témoins de Douala sont approvisionnés normalement.",
        })
        self.stdout.write("  Données de démonstration : OK")


# ---------------------------------------------------------------------------
# Versions anglaises (F02) : ne remplissent que les champs _en encore vides
# ---------------------------------------------------------------------------
EN_MARKET_TYPES = {
    "periodique": ("Periodic market", "A sales site open at regular intervals, especially at the end of the month to support households and civil servants.", "Periodic, according to the published calendar"),
    "temoin": ("Reference store", "A permanent sales point for products, especially local ones, set up in consultation with businesses.", "Every day"),
    "special": ("Special market", "A market held for religious and national holidays and key periods (back to school, end of year).", "Occasional, on event dates"),
    "forain": ("Neighbourhood fair", "A market set up by neighbourhood in a city, as a producers' fair.", "All year round"),
}
EN_MISSIONS = [
    ("Buying at the best price", "To purchase, on the instructions of the President of the Republic, essential consumer goods at the best price in order to build up security stocks, directly or through a service provider."),
    ("Building security stocks", "To build up security stocks to prevent shortages."),
    ("Reference stores", "To set up reference stores selling essential consumer goods, in consultation with businesses."),
    ("MIRAP markets", "To run periodic markets and neighbourhood fairs: the “MIRAP Markets”."),
    ("Local products", "To promote the consumption of local products."),
]
EN_FAQ = {
    "Où a lieu le prochain marché ?": ("Where is the next market?", "See the home page or the activity calendar: each market is published there with its location, dates and opening hours."),
    "La MIRAP fixe-t-elle les prix ?": ("Does MIRAP set prices?", "No. MIRAP does not set market prices: the prices published are those charged at MIRAP sites."),
    "Comment devenir partenaire ?": ("How can I become a partner?", "Read the “Become a partner” page, then fill in the online application form with your supporting documents."),
    "La MIRAP vend-elle en permanence ?": ("Does MIRAP sell all the time?", "No. MIRAP holds markets on specific dates and runs reference stores; it regulates the supply of the market."),
}
EN_PAGES = {
    "presentation": ("Overview", "Established in 2011, MIRAP is a public body for monitoring, purchasing, importing and storing essential consumer goods."),
    "gouvernance": ("Governance and organisation", "MIRAP is under the technical supervision of the Ministry in charge of Trade and the financial supervision of the Ministry of Finance."),
    "mot-administrateur": ("Message from the Administrator", "Text to be provided by the communication department."),
    "conditions-partenariat": ("Become a partner", "Benefits, commitments and requirements — to be finalised by MIRAP."),
    "mentions-legales": ("Legal notice", "Publisher: MIRAP. Hosting: to be completed."),
    "conditions-utilisation": ("Terms of use", "Website terms of use: to be completed."),
    "confidentialite": ("Privacy and cookie policy", "Data collected, purposes, retention periods and individuals' rights: to be completed."),
}
EN_KEY_FIGURES = ["markets held in {annee}", "cities covered", "tonnes of goods sold in {annee}", "partner producers"]
EN_DEMO = {
    "categories": {"Produits alimentaires": "Food products", "Hygiène": "Hygiene"},
    "products": {
        "Riz": ("Rice", "25 kg bag"), "Huile végétale": ("Vegetable oil", "5 L can"), "Sucre": ("Sugar", "5 kg bag"),
        "Farine": ("Flour", "25 kg bag"), "Poisson": ("Fish", "10 kg carton"), "Savon": ("Soap", "Carton of 24"),
    },
    "markets": {
        "Marché de fin de mois — Mvog-Mbi": ("End-of-month market — Mvog-Mbi", ""),
        "Marché forain de Bonabéri": ("Bonabéri neighbourhood fair", "Every Saturday"),
        "Marché spécial de fin d'année": ("End-of-year special market", ""),
        "Magasin-témoin d'Akwa": ("Akwa reference store", ""),
    },
}


def _fill(obj, **values):
    """Renseigne les champs anglais vides ; renvoie True si l'objet a changé."""
    changed = False
    for field, value in values.items():
        if value and not getattr(obj, f"{field}_en", None):
            setattr(obj, f"{field}_en", value)
            changed = True
    if changed:
        obj.save()
    return changed


def fill_english():
    from actualites.models import Article, FactCheck
    from core.models import Alert
    from marches.models import Market
    from produits.models import Product, ProductCategory

    site = SiteSettings.load()
    _fill(site, tagline="Mission for the Regulation of Supplies of Essential Consumer Goods",
          address="PO Box 13 712 Yaoundé — Cameroon")
    for code, (name, desc, opening) in EN_MARKET_TYPES.items():
        for t in MarketType.objects.filter(code=code):
            _fill(t, name=name, description=desc, opening_info=opening)
    for i, (title, desc) in enumerate(EN_MISSIONS):
        for m in Mission.objects.filter(order=i):
            _fill(m, title=title, description=desc)
    for g in GovernanceMember.objects.all():
        _fill(g, position={"Administrateur": "Administrator",
                           "Président du Comité de gestion": "Chairman of the Management Committee"}.get(g.position_fr, ""))
    for o in Office.objects.all():
        _fill(o, name={"Yaoundé": "Head office — Yaoundé", "Douala": "Douala office"}.get(o.city, ""))
    for i, label in enumerate(EN_KEY_FIGURES):
        for k in KeyFigure.objects.filter(order=i):
            _fill(k, label=label)
    for q_fr, (q, a) in EN_FAQ.items():
        for f in FAQ.objects.filter(question_fr=q_fr):
            _fill(f, question=q, answer=a)
    for slug, (title, body) in EN_PAGES.items():
        for p in Page.objects.filter(slug=slug):
            _fill(p, title=title, body=f"<p>{body}</p>")
    # Données de démonstration
    for fr, en in EN_DEMO["categories"].items():
        for c in ProductCategory.objects.filter(name_fr=fr):
            _fill(c, name=en)
    for fr, (name, pack) in EN_DEMO["products"].items():
        for p in Product.objects.filter(name_fr=fr):
            _fill(p, name=name, packaging=pack)
    for fr, (title, recurrence) in EN_DEMO["markets"].items():
        for m in Market.objects.filter(title_fr=fr):
            _fill(m, title=title, recurrence=recurrence, hours_note="8 am – 6 pm")
    for a in Article.objects.filter(title_fr="Lancement du site web officiel de la MIRAP"):
        _fill(a, title="Launch of MIRAP's official website",
              summary="The website becomes the official source of information on MIRAP markets.",
              body="<p>Demonstration content.</p>")
    for f in FactCheck.objects.filter(claim_fr="« Pénurie de sucre à Douala cette semaine »"):
        _fill(f, claim="“Sugar shortage in Douala this week”",
              explanation="Security stocks are sufficient and the reference stores in Douala are being supplied normally.")
    for al in Alert.objects.filter(message_fr="arrivage de riz dans les magasins-témoins de Yaoundé et Douala"):
        _fill(al, message="rice delivery at the reference stores in Yaoundé and Douala")


def apply_legal_content(overwrite=False):
    """Crée les pages réglementaires ; avec overwrite, remplace leurs textes par ceux des maquettes."""
    from core.legal_content import LEGAL_PAGES

    for slug, content in LEGAL_PAGES.items():
        page, created = Page.objects.get_or_create(slug=slug, defaults={"kind": Page.Kind.LEGAL, "status": Page.Status.PUBLISHED})
        if created or overwrite:
            for field, value in content.items():
                setattr(page, field, value.strip())
            page.kind = Page.Kind.LEGAL
            page.save()


DEMO_SALE_NOTE = "démo"
DEMO_WEIGHTS = {"Riz": 25, "Huile végétale": 4.6, "Sucre": 5, "Farine": 25, "Poisson": 10, "Savon": 4}
DEMO_VOLUME = {"Riz": 180, "Huile végétale": 140, "Sucre": 110, "Farine": 70, "Poisson": 55, "Savon": 45}


def create_demo_sales(months=18):
    """Ventes fictives réalistes : une vente par semaine, par produit et par point de vente,
    avec pics en fin d'année, à la rentrée et en fin de mois. Remarque « démo » pour les retrouver."""
    import calendar as cal
    import random
    from datetime import timedelta
    from decimal import Decimal

    from marches.models import Market
    from produits.models import Product, Sale

    if Sale.objects.filter(note=DEMO_SALE_NOTE).exists():
        return 0
    rng = random.Random(2026)
    markets = list(Market.objects.select_related("city", "market_type"))
    products = list(Product.objects.filter(name_fr__in=DEMO_VOLUME))
    if not markets or not products:
        return 0
    for p in products:
        if p.weight_kg is None:
            p.weight_kg = Decimal(str(DEMO_WEIGHTS[p.name_fr]))
            p.save(update_fields=["weight_kg"])
    today = timezone.localdate()
    start = today - timedelta(days=months * 30)
    start -= timedelta(days=start.weekday())
    season = {1: .9, 2: .85, 3: .9, 4: 1.0, 5: .95, 6: .9, 7: .95, 8: 1.05, 9: 1.3, 10: 1.0, 11: 1.05, 12: 1.6}
    rows, day = [], start
    while day <= today:
        last_week = day.day > cal.monthrange(day.year, day.month)[1] - 7
        growth = 1 + (day - start).days / 365 * 0.12
        for m in markets:
            for p in products:
                base = DEMO_VOLUME[p.name_fr] * season[day.month] * growth * (1.35 if last_week else 1)
                qty = max(1, int(rng.gauss(base, base * .18)))
                rows.append(Sale(date=day + timedelta(days=rng.randint(0, 5)), product=p, market=m,
                                 quantity=Decimal(qty), note=DEMO_SALE_NOTE))
        day += timedelta(days=7)
    for sale in rows:  # save() calcule ville, type, prix et montant
        if sale.date <= today:
            sale.save()
    return Sale.objects.filter(note=DEMO_SALE_NOTE).count()
