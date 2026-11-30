from django import forms
from django.utils.translation import gettext_lazy as _

from core.forms import AntiSpamMixin, validate_upload

from .models import PartnerApplication


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleFileField(forms.FileField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", MultipleFileInput(attrs={"accept": ".pdf,.jpg,.jpeg,.png,.webp"}))
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        single = super().clean
        if isinstance(data, (list, tuple)):
            return [single(d, initial) for d in data if d]
        return [single(data, initial)] if data else []


class PartnerApplicationForm(AntiSpamMixin, forms.ModelForm):
    MAX_FILES = 5

    attachments = MultipleFileField(
        label=_("Justificatifs"),
        required=True,
        help_text=_(
            "Pièce d'identité ou statut de la coopérative / GIC ; RCCM et NIU pour les entreprises. "
            "PDF ou image, 5 Mo maximum par fichier."
        ),
    )
    accepts_terms = forms.BooleanField(required=True, label=_("J'ai lu et j'accepte les conditions de partenariat."))
    accepts_data_processing = forms.BooleanField(
        required=True, label=_("J'accepte le traitement de mes données par la MIRAP pour l'étude de ma candidature.")
    )
    accepts_publication = forms.BooleanField(
        required=False, label=_("J'accepte, si ma candidature est retenue, de figurer dans l'annuaire des partenaires.")
    )

    class Meta:
        model = PartnerApplication
        fields = [
            "partner_type", "organization", "contact_name",
            "phone", "email", "region", "department", "locality",
            "products_offered", "monthly_capacity", "seasonality",
            "accepts_terms", "accepts_data_processing", "accepts_publication",
        ]
        widgets = {
            "products_offered": forms.Textarea(attrs={"rows": 3}),
            "phone": forms.TextInput(attrs={"type": "tel", "placeholder": "+237 6XX XX XX XX"}),
        }

    def clean_attachments(self):
        files = self.cleaned_data.get("attachments") or []
        if len(files) > self.MAX_FILES:
            raise forms.ValidationError(_("%(n)d fichiers maximum.") % {"n": self.MAX_FILES})
        for f in files:
            validate_upload(f)
        return files
