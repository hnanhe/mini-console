from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction

from .models import Site, Verification
from .verification import verifier

ECHECS_AVANT_ALERTE = 3


@shared_task(
    autoretry_for=(OSError,),
    retry_backoff=30,
    max_retries=3,
    soft_time_limit=30,
    time_limit=40,
)
def envoyer_alerte(sujet, message):
    """Tâche séparée : si l'envoi échoue, on le réessaie sans refaire la vérification."""
    if not settings.ALERTE_DESTINATAIRE:
        return "aucun destinataire configuré"
    send_mail(sujet, message, None, [settings.ALERTE_DESTINATAIRE])
    return "e-mail envoyé"


@shared_task(soft_time_limit=30, time_limit=40)
def verifier_site(site_id):
    site = Site.objects.filter(pk=site_id).first()
    if site is None:
        return "site supprimé"
    resultat = verifier(site.url)

    # Verrou sur le site : deux workers ne peuvent pas envoyer la même alerte
    with transaction.atomic():
        site = Site.objects.select_for_update().filter(pk=site_id).first()
        if site is None:
            return "site supprimé"
        verification = Verification.objects.create(site=site, **resultat)
        derniers = list(site.verifications.values_list("ok", flat=True)[:ECHECS_AVANT_ALERTE])
        en_panne = len(derniers) == ECHECS_AVANT_ALERTE and not any(derniers)

        if en_panne and not site.en_alerte:
            changer_etat(site, True, "EN PANNE", verification)
        elif verification.ok and site.en_alerte:
            changer_etat(site, False, "de nouveau en ligne", verification)
    return str(verification)


def changer_etat(site, en_alerte, etat, verification):
    site.en_alerte = en_alerte
    site.save(update_fields=["en_alerte"])
    sujet = f"[Mini-console] {site.nom} : {etat}"
    detail = verification.erreur or f"code HTTP {verification.code_http}"
    message = f"Site : {site.nom}\nAdresse : {site.url}\nÉtat : {etat}\nDétail : {detail}\n"
    # Le message part seulement une fois la base enregistrée
    transaction.on_commit(lambda: envoyer_alerte.delay(sujet, message))


@shared_task
def verifier_sites_actifs():
    """Appelée par Beat : envoie une tâche par site actif."""
    ids = list(Site.objects.filter(actif=True).values_list("pk", flat=True))
    for site_id in ids:
        verifier_site.delay(site_id)
    return f"{len(ids)} site(s) à vérifier"
