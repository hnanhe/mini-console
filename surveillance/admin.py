from django.contrib import admin

from .models import Site, Verification
from .tasks import verifier_site


@admin.register(Site)
class SiteAdmin(admin.ModelAdmin):
    list_display = ["nom", "url", "actif", "en_alerte"]
    list_filter = ["actif"]
    actions = ["verifier_maintenant"]

    @admin.action(description="Vérifier maintenant")
    def verifier_maintenant(self, request, queryset):
        for site in queryset:
            verifier_site.delay(site.pk)
        self.message_user(request, f"{queryset.count()} vérification(s) envoyée(s) aux workers.")


@admin.register(Verification)
class VerificationAdmin(admin.ModelAdmin):
    list_display = ["date", "site", "ok", "code_http", "temps_ms", "certificat_expire_le", "erreur"]
    list_filter = ["ok", "site"]
    list_select_related = ["site"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
