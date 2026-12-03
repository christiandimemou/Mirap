from django.contrib import admin, messages
from django.http import HttpResponseRedirect
from django.utils.html import format_html
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from modeltranslation.admin import TranslationAdmin, TranslationTabularInline

from core.admin_mixins import WorkflowAdminMixin
from core.notifications import send_templated
from core.roles import is_validator

from .models import ApplicationAttachment, Partner, PartnerApplication, Tender, TenderDocument
from .services import create_partner_from_application, existing_profile, profile_form_url


@admin.register(Partner)
class PartnerAdmin(WorkflowAdminMixin, TranslationAdmin):
    list_display = ("name", "category", "region", "publication_consent", "show_on_home", "order")
    list_filter = ("category", "region", "publication_consent")
    search_fields = ("name", "products_text")
    filter_horizontal = ("products",)
    list_editable = ("order", "show_on_home")


class AttachmentInline(admin.TabularInline):
    model = ApplicationAttachment
    extra = 0
    readonly_fields = ("file", "uploaded_at")
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(PartnerApplication)
class PartnerApplicationAdmin(admin.ModelAdmin):
    """Suivi des candidatures : reçue → en étude → acceptée / refusée (P08).
    Accès réservé aux validateurs (données personnelles, 9.2)."""

    list_display = ("created_at", "organization", "partner_type", "region", "phone", "state")
    list_filter = ("state", "partner_type", "region")
    search_fields = ("organization", "contact_name", "email", "products_offered")
    inlines = [AttachmentInline]
    actions = ["mark_review", "accept", "refuse", "publish_in_directory"]
    readonly_fields = (
        "partner_type", "organization", "contact_name", "phone", "email", "region", "department",
        "locality", "products_offered", "monthly_capacity", "seasonality", "accepts_terms",
        "accepts_data_processing", "accepts_publication", "created_at", "handled_by",
        "decision_notified_at", "partner",
    )
    fieldsets = (
        (_("Identification"), {"fields": ("partner_type", "organization", "contact_name")}),
        (_("Coordonnées"), {"fields": ("phone", "email", "region", "department", "locality")}),
        (_("Offre"), {"fields": ("products_offered", "monthly_capacity", "seasonality")}),
        (_("Consentements"), {"fields": ("accepts_terms", "accepts_data_processing", "accepts_publication")}),
        (_("Traitement"), {"fields": ("state", "internal_comments", "handled_by", "decision_notified_at", "partner", "created_at")}),
    )

    def has_module_permission(self, request):
        return is_validator(request.user) or super().has_module_permission(request)

    def get_readonly_fields(self, request, obj=None):
        return list(super().get_readonly_fields(request, obj)) + ["profile_link"]

    def get_fieldsets(self, request, obj=None):
        fieldsets = list(super().get_fieldsets(request, obj))
        if obj and obj.state == PartnerApplication.State.ACCEPTED:
            fieldsets.append((_("Portrait sur le site"), {"fields": ("profile_link",)}))
        return fieldsets

    @admin.display(description=_("Portrait du partenaire"))
    def profile_link(self, obj):
        profile = existing_profile(obj.partner)
        label = _("Modifier le portrait") if profile else _("Créer le portrait")
        html = format_html('<a class="button" href="{}">{}</a>', profile_form_url(obj), label)
        if profile and profile.is_published:
            html += format_html(' &nbsp;<a href="{}" target="_blank" rel="noopener">{}</a>', profile.get_absolute_url(), _("Voir sur le site"))
        return html

    # --- Décision --------------------------------------------------------
    def _notify(self, app):
        send_templated(
            _("Votre candidature de partenariat MIRAP"),
            "emails/application_decision.txt",
            {"application": app},
            [app.email],
        )
        app.decision_notified_at = timezone.now()

    def _set_state(self, request, queryset, state, notify):
        for app in queryset:
            app.state = state
            app.handled_by = request.user
            if notify:
                self._notify(app)
            app.save()
            if state == PartnerApplication.State.ACCEPTED:
                create_partner_from_application(app, request.user)
            self.log_change(request, app, f"Statut : {app.get_state_display()}")

    def save_model(self, request, obj, form, change):
        """Changement de statut depuis la fiche : même traitement que les actions."""
        previous = PartnerApplication.objects.filter(pk=obj.pk).values_list("state", flat=True).first() if change else None
        decided = obj.state in (PartnerApplication.State.ACCEPTED, PartnerApplication.State.REFUSED)
        if decided and obj.state != previous:
            obj.handled_by = request.user
            self._notify(obj)
        super().save_model(request, obj, form, change)
        if obj.state == PartnerApplication.State.ACCEPTED and previous != PartnerApplication.State.ACCEPTED:
            create_partner_from_application(obj, request.user)
            request._open_profile_for = obj

    def response_change(self, request, obj):
        """Candidature acceptée → ouverture automatique du formulaire de portrait."""
        app = getattr(request, "_open_profile_for", None)
        if app is not None:
            return self._redirect_to_profile(request, app)
        return super().response_change(request, obj)

    def _redirect_to_profile(self, request, app):
        if app.accepts_publication:
            msg = _("Candidature de « %(org)s » acceptée : le candidat est informé et sa fiche annuaire est créée. "
                    "Complétez maintenant son portrait (photo, présentation) ; il s'affichera sur le site dès l'enregistrement.")
            self.message_user(request, msg % {"org": app.organization}, messages.SUCCESS)
        else:
            msg = _("Candidature de « %(org)s » acceptée. Le candidat n'a pas donné son accord de publication : "
                    "le portrait est préparé en brouillon et ne s'affichera pas sur le site sans son accord.")
            self.message_user(request, msg % {"org": app.organization}, messages.WARNING)
        return HttpResponseRedirect(profile_form_url(app))

    @admin.action(description=_("Passer « En étude »"))
    def mark_review(self, request, queryset):
        self._set_state(request, queryset, PartnerApplication.State.REVIEW, notify=False)

    @admin.action(description=_("Accepter, informer le candidat et créer son portrait"))
    def accept(self, request, queryset):
        apps = list(queryset.exclude(state=PartnerApplication.State.ACCEPTED))
        self._set_state(request, PartnerApplication.objects.filter(pk__in=[a.pk for a in apps]),
                        PartnerApplication.State.ACCEPTED, notify=True)
        if len(apps) == 1:
            return self._redirect_to_profile(request, PartnerApplication.objects.get(pk=apps[0].pk))
        self.message_user(
            request,
            _("%d candidature(s) acceptée(s). Ouvrez chaque candidature et cliquez sur « Créer le portrait ».") % len(apps),
            messages.SUCCESS,
        )

    @admin.action(description=_("Refuser et informer le candidat"))
    def refuse(self, request, queryset):
        self._set_state(request, queryset, PartnerApplication.State.REFUSED, notify=True)

    @admin.action(description=_("Publier dans l'annuaire (candidatures acceptées)"))
    def publish_in_directory(self, request, queryset):
        created = 0
        for app in queryset.filter(state=PartnerApplication.State.ACCEPTED, partner__isnull=True):
            create_partner_from_application(app, request.user)
            created += 1
        self.message_user(request, _("%d partenaire(s) ajouté(s) à l'annuaire.") % created, messages.SUCCESS)


class TenderDocumentInline(TranslationTabularInline):
    model = TenderDocument
    extra = 1


@admin.register(Tender)
class TenderAdmin(WorkflowAdminMixin, TranslationAdmin):
    list_display = ("reference", "title", "publication_date", "deadline", "awarded")
    list_filter = ("awarded",)
    search_fields = ("reference", "title")
    inlines = [TenderDocumentInline]
