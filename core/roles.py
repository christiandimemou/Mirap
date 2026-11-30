"""Rôles de l'espace d'administration (7.1)."""

EDITOR = "Éditeur"
VALIDATOR = "Validateur"
TECH_ADMIN = "Administrateur technique"


def in_group(user, name):
    return user.is_authenticated and user.groups.filter(name=name).exists()


def is_validator(user):
    return user.is_superuser or in_group(user, VALIDATOR)


def validator_emails():
    from django.contrib.auth import get_user_model

    User = get_user_model()
    return list(
        User.objects.filter(groups__name=VALIDATOR, is_active=True)
        .exclude(email="")
        .values_list("email", flat=True)
        .distinct()
    )
