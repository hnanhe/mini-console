from celery import shared_task

from .models import Site, Verification
from .verification import verifier


@shared_task(soft_time_limit=30, time_limit=40)
def verifier_site(site_id):
    site = Site.objects.filter(pk=site_id).first()
    if site is None:
        return "site supprimé"
    verification = Verification.objects.create(site=site, **verifier(site.url))
    return str(verification)


@shared_task
def verifier_sites_actifs():
    """Appelée par Beat : envoie une tâche par site actif."""
    ids = list(Site.objects.filter(actif=True).values_list("pk", flat=True))
    for site_id in ids:
        verifier_site.delay(site_id)
    return f"{len(ids)} site(s) à vérifier"
