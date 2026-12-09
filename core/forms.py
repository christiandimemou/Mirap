from django import forms
from django.conf import settings
from django.core import signing
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

from .models import ContactMessage

ALLOWED_UPLOAD_TYPES = {
    ".pdf": "application/pdf",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
}
MIN_FILL_SECONDS = 3


def validate_upload(f, allowed=ALLOWED_UPLOAD_TYPES):
    """Contrôle des fichiers envoyés (9.2) : extension, signature, taille."""
    name = f.name.lower()
    ext = "." + name.rsplit(".", 1)[-1] if "." in name else ""
    if ext not in allowed:
        raise ValidationError(_("Format non accepté (PDF, JPG, PNG ou WEBP uniquement)."))
    if f.size > settings.MAX_UPLOAD_SIZE:
        raise ValidationError(_("Le fichier « %(name)s » dépasse 5 Mo."), params={"name": f.name})
    head = f.read(8)
    f.seek(0)
    signatures = {
        ".pdf": [b"%PDF"],
        ".jpg": [b"\xff\xd8\xff"],
        ".jpeg": [b"\xff\xd8\xff"],
        ".png": [b"\x89PNG"],
        ".webp": [b"RIFF"],
    }
    if not any(head.startswith(sig) for sig in signatures[ext]):
        raise ValidationError(_("Le contenu du fichier ne correspond pas à son extension."))


class AntiSpamMixin(forms.Form):
    """Protection anti-spam sans service tiers : champ piège invisible
    + délai minimum de remplissage (jeton signé)."""

    website = forms.CharField(
        required=False, label="",
        widget=forms.TextInput(attrs={"autocomplete": "off", "tabindex": "-1", "class": "hp-field"}),
    )
    form_token = forms.CharField(required=False, widget=forms.HiddenInput)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.is_bound:
            self.initial["form_token"] = signing.TimestampSigner(salt="antispam").sign("ok")

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("website"):
            raise ValidationError(_("Envoi refusé."))
        token = cleaned.get("form_token", "")
        signer = signing.TimestampSigner(salt="antispam")
        try:
            signer.unsign(token, max_age=60 * 60 * 6)
        except signing.BadSignature:
            raise ValidationError(_("Le formulaire a expiré, veuillez recharger la page."))
        # Formulaire rempli trop vite = robot
        try:
            signer.unsign(token, max_age=MIN_FILL_SECONDS)
        except signing.SignatureExpired:
            pass  # délai minimum respecté
        else:
            raise ValidationError(_("Envoi trop rapide, veuillez patienter quelques secondes."))
        return cleaned


class ContactForm(AntiSpamMixin, forms.ModelForm):
    consent = forms.BooleanField(
        required=True,
        label=_("J'accepte que mes données soient utilisées par la MIRAP pour traiter ma demande."),
    )

    class Meta:
        model = ContactMessage
        fields = [
            "subject", "name", "email", "phone", "message",
            "report_product", "report_city", "report_place", "report_date", "report_photo",
            "consent",
        ]
        widgets = {
            "message": forms.Textarea(attrs={"rows": 5}),
            "report_date": forms.DateInput(attrs={"type": "date"}),
        }

    def clean_report_photo(self):
        photo = self.cleaned_data.get("report_photo")
        if photo:
            validate_upload(photo, {k: v for k, v in ALLOWED_UPLOAD_TYPES.items() if k != ".pdf"})
        return photo

    REPORT_FIELDS = ("report_product", "report_city", "report_place", "report_date", "report_photo")

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("subject") == ContactMessage.Subject.REPORT:
            for field in ("report_product", "report_city"):
                if not cleaned.get(field):
                    self.add_error(field, _("Ce champ est requis pour un signalement."))
        else:
            # Détails du signalement : uniquement pour l'objet « Signalement »
            for field in self.REPORT_FIELDS:
                cleaned[field] = None if field in ("report_date", "report_photo") else ""
                self.errors.pop(field, None)
        return cleaned


class SearchForm(forms.Form):
    q = forms.CharField(label=_("Rechercher"), max_length=100, required=False)
