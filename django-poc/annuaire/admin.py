from django.contrib import admin, messages
from django.utils import timezone

from .models import (
    Association,
    ContactJournal,
    Livre,
    Praticien,
    PraticienContact,
    Signalement,
    SiteSetting,
    SuggestionAssociation,
    SuggestionLivre,
    SuggestionPraticien,
    Video,
)
from .youtube import id_video_youtube, url_chaine_youtube


class PraticienContactInline(admin.StackedInline):
    model = PraticienContact
    extra = 0
    fields = ("email", "actif", "consentement", "token_desact")
    readonly_fields = ("token_desact",)


@admin.register(Praticien)
class PraticienAdmin(admin.ModelAdmin):
    list_display = ("nom", "type", "ville", "departement", "statut", "confirmations", "contact_ok")
    list_filter = ("statut", "type", "departement", "teleconsultation")
    search_fields = ("nom", "ville", "adeli", "departement")
    inlines = [PraticienContactInline]

    @admin.display(boolean=True, description="Contact")
    def contact_ok(self, obj):
        return obj.contact_actif()

    def save_formset(self, request, form, formset, change):
        instances = formset.save(commit=False)
        for obj in instances:
            if isinstance(obj, PraticienContact) and obj.actif and not obj.consentement:
                obj.consentement = timezone.now()
            obj.save()
        formset.save_m2m()
        for obj in formset.deleted_objects:
            obj.delete()


@admin.action(description="Publier les suggestions sélectionnées")
def publier_suggestions_praticien(modeladmin, request, queryset):
    ok = 0
    for suggestion in queryset.filter(statut=SuggestionPraticien.Statut.EN_ATTENTE):
        try:
            suggestion.publier()
            ok += 1
        except ValueError as exc:
            messages.error(request, f"{suggestion.nom} : {exc}")
    messages.success(request, f"{ok} fiche(s) publiée(s).")


@admin.action(description="Refuser les suggestions sélectionnées")
def refuser_suggestions_praticien(modeladmin, request, queryset):
    n = queryset.update(statut=SuggestionPraticien.Statut.REFUSE)
    messages.success(request, f"{n} suggestion(s) refusée(s).")


@admin.register(SuggestionPraticien)
class SuggestionPraticienAdmin(admin.ModelAdmin):
    list_display = ("nom", "type", "ville", "departement", "statut", "created_at")
    list_filter = ("statut", "type")
    search_fields = ("nom", "ville", "adeli")
    actions = [publier_suggestions_praticien, refuser_suggestions_praticien]


@admin.register(Association)
class AssociationAdmin(admin.ModelAdmin):
    list_display = ("nom", "ville", "departement", "type_association", "statut")
    list_filter = ("statut", "type_association", "departement")
    search_fields = ("nom", "ville", "services")


@admin.action(description="Publier les associations sélectionnées")
def publier_suggestions_asso(modeladmin, request, queryset):
    ok = 0
    for suggestion in queryset.filter(statut=SuggestionAssociation.Statut.EN_ATTENTE):
        suggestion.publier()
        ok += 1
    messages.success(request, f"{ok} association(s) publiée(s).")


@admin.register(SuggestionAssociation)
class SuggestionAssociationAdmin(admin.ModelAdmin):
    list_display = ("nom", "ville", "departement", "statut", "created_at")
    list_filter = ("statut",)
    search_fields = ("nom", "ville")
    actions = [publier_suggestions_asso]


@admin.register(Livre)
class LivreAdmin(admin.ModelAdmin):
    list_display = ("titre", "auteur", "annee", "categorie", "type", "statut")
    list_filter = ("statut", "type", "categorie")
    search_fields = ("titre", "auteur")


@admin.action(description="Publier les livres sélectionnés")
def publier_suggestions_livre(modeladmin, request, queryset):
    ok = 0
    for suggestion in queryset.filter(statut=SuggestionLivre.Statut.EN_ATTENTE):
        suggestion.publier()
        ok += 1
    messages.success(request, f"{ok} livre(s) publié(s).")


@admin.register(SuggestionLivre)
class SuggestionLivreAdmin(admin.ModelAdmin):
    list_display = ("titre", "auteur", "statut", "created_at")
    list_filter = ("statut",)
    actions = [publier_suggestions_livre]


@admin.register(Video)
class VideoAdmin(admin.ModelAdmin):
    list_display = ("titre", "chaine", "type", "youtube_id")
    list_filter = ("type",)
    search_fields = ("titre", "chaine")

    def save_model(self, request, obj, form, change):
        source = obj.url or ""
        vid = id_video_youtube(source) if source else obj.youtube_id
        chaine = url_chaine_youtube(source) if source else None
        if vid:
            obj.type = Video.Type.VIDEO
            obj.youtube_id = vid
            obj.url = None
        elif chaine:
            obj.type = Video.Type.CHAINE
            obj.url = chaine
            obj.youtube_id = None
        super().save_model(request, obj, form, change)


@admin.register(Signalement)
class SignalementAdmin(admin.ModelAdmin):
    list_display = ("motif", "praticien_nom", "association_nom", "statut", "created_at")
    list_filter = ("statut",)
    search_fields = ("motif", "praticien_nom", "association_nom", "detail")


@admin.register(ContactJournal)
class ContactJournalAdmin(admin.ModelAdmin):
    list_display = ("praticien", "email_visiteur", "ip", "created_at")
    readonly_fields = ("praticien", "email_visiteur", "ip", "created_at")

    def has_add_permission(self, request):
        return False


@admin.register(SiteSetting)
class SiteSettingAdmin(admin.ModelAdmin):
    list_display = ("cle", "valeur")
    search_fields = ("cle",)


admin.site.site_header = "Annuaire TSA — administration"
admin.site.site_title = "Annuaire TSA"
admin.site.index_title = "Back-office"
