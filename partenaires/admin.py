from django.contrib import admin, messages
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from modeltranslation.admin import TranslationAdmin, TranslationTabularInline

from core.admin_mixins import WorkflowAdminMixin
from core.notifications import send_templated
from core.roles import is_validator

from .models import ApplicationAttachment, Partner, PartnerApplication, Tender, TenderDocument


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

    def _set_state(self, request, queryset, state, notify):
        for app in queryset:
            app.state = state
            app.handled_by = request.user
            if notify:
                send_templated(
                    _("Votre candidature de partenariat MIRAP"),
                    "emails/application_decision.txt",
                    {"application": app},
                    [app.email],
                )
                app.decision_notified_at = timezone.now()
            app.save()
            self.log_change(request, app, f"Statut : {app.get_state_display()}")

    @admin.action(description=_("Passer « En étude »"))
    def mark_review(self, request, queryset):
        self._set_state(request, queryset, PartnerApplication.State.REVIEW, notify=False)

    @admin.action(description=_("Accepter et informer le candidat"))
    def accept(self, request, queryset):
        self._set_state(request, queryset, PartnerApplication.State.ACCEPTED, notify=True)

    @admin.action(description=_("Refuser et informer le candidat"))
    def refuse(self, request, queryset):
        self._set_state(request, queryset, PartnerApplication.State.REFUSED, notify=True)

    @admin.action(description=_("Publier dans l'annuaire (candidatures acceptées)"))
    def publish_in_directory(self, request, queryset):
        created = 0
        for app in queryset.filter(state=PartnerApplication.State.ACCEPTED, partner__isnull=True):
            partner = Partner(
                name=app.organization,
                category=app.partner_type,
                region=app.region,
                products_text=app.products_offered[:300],
                phone=app.phone,
                email=app.email,
                publication_consent=app.accepts_publication,
                created_by=request.user,
            )
            if app.accepts_publication:
                partner.approve(request.user)
            partner.save()
            app.partner = partner
            app.save(update_fields=["partner"])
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
