import socket
import ssl
import time
from datetime import datetime, timezone
from urllib.parse import urlsplit

import requests
from celery.exceptions import SoftTimeLimitExceeded


def expiration_certificat(url):
    """Renvoie la date de fin du certificat, ou None si le site est en HTTP."""
    adresse = urlsplit(url)
    if adresse.scheme != "https":
        return None
    contexte = ssl.create_default_context()
    port = adresse.port or 443
    with socket.create_connection((adresse.hostname, port), timeout=5) as connexion:
        with contexte.wrap_socket(connexion, server_hostname=adresse.hostname) as tls:
            fin = ssl.cert_time_to_seconds(tls.getpeercert()["notAfter"])
    return datetime.fromtimestamp(fin, tz=timezone.utc).date()


def message_erreur(exc):
    """Traduit une exception en message court. L'ordre des tests compte."""
    if isinstance(exc, SoftTimeLimitExceeded):
        return "vérification trop longue"
    if isinstance(exc, (requests.exceptions.SSLError, ssl.SSLError)):
        return "certificat invalide ou expiré"
    if isinstance(exc, (requests.Timeout, TimeoutError)):
        return "délai dépassé"
    if isinstance(exc, (requests.ConnectionError, OSError)) and not isinstance(exc, ValueError):
        return "connexion impossible (nom inconnu ou port fermé)"
    return "adresse invalide"


def verifier(url):
    resultat = {
        "ok": False,
        "code_http": None,
        "temps_ms": None,
        "certificat_expire_le": None,
        "erreur": "",
    }
    try:
        debut = time.perf_counter()
        with requests.get(url, timeout=(5, 10), stream=True) as reponse:
            resultat["temps_ms"] = round((time.perf_counter() - debut) * 1000)
            resultat["code_http"] = reponse.status_code
            resultat["ok"] = reponse.status_code < 400
        resultat["certificat_expire_le"] = expiration_certificat(url)
    except (SoftTimeLimitExceeded, requests.RequestException, OSError, ValueError) as exc:
        resultat["ok"] = False
        resultat["erreur"] = message_erreur(exc)
    return resultat
