"""
Circuit de validation dans l'administration (7.2).

- Éditeur : crée et modifie, peut passer un contenu de « Brouillon » à
  « En validation » ; ne peut pas publier.
- Validateur : publie ou refuse (avec commentaire).
- Chaque transition est tracée dans le journal Django (LogEntry).
"""

from django.contrib import admin, messages
from django.utils import timezone
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

from .models import Publishable
from .notifications import _send, notify_validators
from .roles import is_validator

STATUS_COLORS = {
    Publishable.Status.DRAFT: "#6b7280",
    Publishable.Status.PENDING: "#d4a017",
    Publishable.Status.PUBLISHED: "#1f5c36",
    Publishable.Status.REJECTED: "#b3412b",
}


class WorkflowAdminMixin:
    workflow_readonly = ("created_by", "submitted_at", "validated_by", "published_at")
    actions = ["action_submit", "action_approve", "action_reject"]

    # --- Affichage ---------------------------------------------------------
    @admin.display(description=_("Statut"), ordering="status")
    def status_badge(self, obj):
        return format_html(
            '<span style="background:{};color:#fff;padding:2px 8px;border-radius:10px;font-size:11px">{}</span>',
            STATUS_COLORS.get(obj.status, "#6b7280"),
            obj.get_status_display(),
        )

    def get_list_display(self, request):
        display = list(super().get_list_display(request))
        if "status_badge" not in display:
            display.append("status_badge")
        return display

    def get_list_filter(self, request):
        filters = list(super().get_list_filter(request))
        if "status" not in filters:
            filters.insert(0, "status")
        return filters

    def get_readonly_fields(self, request, obj=None):
        fields = list(super().get_readonly_fields(request, obj)) + list(self.workflow_readonly)
        if not is_validator(request.user):
            fields.append("review_comment")
        return fields

    def formfield_for_choice_field(self, db_field, request, **kwargs):
        if db_field.name == "status" and not is_validator(request.user):
            allowed = {Publishable.Status.DRAFT, Publishable.Status.PENDING}
            obj_id = request.resolver_match.kwargs.get("object_id") if request.resolver_match else None
            if obj_id:
                current = self.model.objects.filter(pk=obj_id).values_list("status", flat=True).first()
                if current:
                    allowed.add(current)
            kwargs["choices"] = [c for c in Publishable.Status.choices if c[0] in allowed]
        return super().formfield_for_choice_field(db_field, request, **kwargs)

    # --- Enregistrement ----------------------------------------------------
    def save_model(self, request, obj, form, change):
        previous = None
        if change:
            previous = self.model.objects.filter(pk=obj.pk).values_list("status", flat=True).first()
        if not change and not obj.created_by_id:
            obj.created_by = request.user

        if obj.status == Publishable.Status.PENDING and previous != Publishable.Status.PENDING:
            obj.submitted_at = timezone.now()
        if obj.status == Publishable.Status.PUBLISHED and previous != Publishable.Status.PUBLISHED:
            obj.approve(request.user)
        if obj.status == Publishable.Status.REJECTED and previous != Publishable.Status.REJECTED:
            obj.validated_by = request.user

        super().save_model(request, obj, form, change)

        if obj.status != previous:
            self._notify_transition(request, obj)

    def _notify_transition(self, request, obj):
        label = f"{self.model._meta.verbose_name} « {obj} »"
        url = request.build_absolute_uri(
            f"/admin/{obj._meta.app_label}/{obj._meta.model_name}/{obj.pk}/change/"
        )
        if obj.status == Publishable.Status.PENDING:
            notify_validators(
                f"{label} à valider",
                f"Un contenu a été soumis par {request.user} et attend votre validation "
                f"(délai cible : 48 à 72 h).\n\n{label}\n{url}",
            )
        elif obj.status in (Publishable.Status.PUBLISHED, Publishable.Status.REJECTED) and obj.created_by:
            if obj.created_by_id != request.user.pk:
                verdict = "publié" if obj.status == Publishable.Status.PUBLISHED else "refusé"
                body = f"{label} a été {verdict} par {request.user}.\n"
                if obj.review_comment:
                    body += f"\nCommentaire : {obj.review_comment}\n"
                _send(f"[MIRAP] Contenu {verdict}", body + f"\n{url}", [obj.created_by.email])

    # --- Actions groupées --------------------------------------------------
    def _transition(self, request, queryset, target, allowed_from):
        count = 0
        for obj in queryset:
            if obj.status not in allowed_from:
                continue
            if target == Publishable.Status.PENDING:
                obj.submit()
            elif target == Publishable.Status.PUBLISHED:
                obj.approve(request.user)
            else:
                obj.reject(request.user)
            obj.save()
            self.log_change(request, obj, f"Statut : {obj.get_status_display()}")
            self._notify_transition(request, obj)
            count += 1
        return count

    @admin.action(description=_("Soumettre à validation"))
    def action_submit(self, request, queryset):
        n = self._transition(
            request, queryset, Publishable.Status.PENDING,
            {Publishable.Status.DRAFT, Publishable.Status.REJECTED},
        )
        self.message_user(request, _("%d élément(s) soumis à validation.") % n, messages.SUCCESS)

    @admin.action(description=_("Valider et publier"))
    def action_approve(self, request, queryset):
        if not is_validator(request.user):
            self.message_user(request, _("Seul un validateur peut publier."), messages.ERROR)
            return
        n = self._transition(
            request, queryset, Publishable.Status.PUBLISHED,
            {Publishable.Status.DRAFT, Publishable.Status.PENDING, Publishable.Status.REJECTED},
        )
        self.message_user(request, _("%d élément(s) publié(s).") % n, messages.SUCCESS)

    @admin.action(description=_("Refuser (ajoutez le commentaire dans la fiche)"))
    def action_reject(self, request, queryset):
        if not is_validator(request.user):
            self.message_user(request, _("Seul un validateur peut refuser."), messages.ERROR)
            return
        n = self._transition(request, queryset, Publishable.Status.REJECTED, {Publishable.Status.PENDING})
        self.message_user(request, _("%d élément(s) refusé(s).") % n, messages.WARNING)

    def get_actions(self, request):
        actions = super().get_actions(request)
        if not is_validator(request.user):
            actions.pop("action_approve", None)
            actions.pop("action_reject", None)
        return actions
