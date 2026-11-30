# MIRAP — Site web institutionnel

Django 5.2 · PostgreSQL · bilingue FR/EN (django-modeltranslation). Référence : CDC-MIRAP-2026-01.

## Installation

```bash
python -m venv venv && venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env          # puis renseigner SECRET_KEY
python manage.py migrate
python manage.py init_mirap     # rôles, types de marchés, contenus de référence
python manage.py init_mirap --demo   # (optionnel) données de démonstration
python manage.py createsuperuser
python manage.py runserver
```

## Applications

| App | Pages du CDC |
|---|---|
| `core` | P01 Accueil, P02 La MIRAP, P13 FAQ, P14 Contact, P15 Pages réglementaires, F01 alerte, F06 recherche, F07 chiffres clés, circuit de validation |
| `marches` | P03 Nos marchés, P05 Carte, P06 Calendrier |
| `produits` | P04 Produits et prix, P07 Produits du terroir |
| `partenaires` | P08 Espace partenaires, P09 Appels d'offres |
| `actualites` | P10 Actualités, P11 Médiathèque, P12 Documents |

## Rôles (administration)

Les groupes **Éditeur**, **Validateur** et **Administrateur technique** sont créés par `init_mirap`.
Affecter chaque compte à un groupe et cocher « Statut équipe ».

## Traductions (FR / EN)

**Textes de l'interface** (menus, boutons, libellés, e-mails, URLs) : `locale/en/LC_MESSAGES/django.po`.
GNU gettext n'étant pas requis, utiliser la commande du projet :

```bash
python manage.py traductions --extract   # après ajout de textes dans les templates / le code
python manage.py traductions --missing   # liste ce qui reste à traduire
# saisir les traductions dans django.po (Poedit ou éditeur de texte)
python manage.py traductions --compile   # obligatoire pour que les traductions s'affichent
```

**Contenus** (marchés, produits, actualités, pages, FAQ…) : chaque fiche de l'administration
comporte un champ `[fr]` et un champ `[en]`. Si le champ anglais est vide, le texte français s'affiche.
