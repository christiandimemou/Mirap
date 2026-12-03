"""Validation des documents PDF déposés via l'administration (9.2 : contrôle des fichiers envoyés)."""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils.deconstruct import deconstructible
from django.utils.translation import gettext_lazy as _


@deconstructible
class PdfValidator:
    """Accepte uniquement un vrai PDF (extension + signature %PDF) sous la taille maximale."""

    def __call__(self, f):
        name = (getattr(f, "name", "") or "").lower()
        if not name.endswith(".pdf"):
            raise ValidationError(_("Seuls les fichiers PDF sont acceptés."))
        max_size = getattr(settings, "MAX_DOCUMENT_SIZE", 20 * 1024 * 1024)
        if f.size > max_size:
            raise ValidationError(
                _("Le fichier dépasse la taille maximale de %(max)d Mo."), params={"max": max_size // (1024 * 1024)}
            )
        try:
            pos = f.tell()
            f.seek(0)
            head = f.read(5)
            f.seek(pos)
        except (AttributeError, OSError, ValueError):
            return
        if head and not head.startswith(b"%PDF"):
            raise ValidationError(_("Le contenu du fichier n'est pas un PDF valide."))

    def __eq__(self, other):
        return isinstance(other, PdfValidator)


validate_pdf = PdfValidator()
