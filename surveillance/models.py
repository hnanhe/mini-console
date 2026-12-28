from django.db import models


class Site(models.Model):
    nom = models.CharField(max_length=100)
    url = models.URLField("adresse", unique=True)
    actif = models.BooleanField(default=True)
    en_alerte = models.BooleanField("en alerte", default=False, editable=False)

    class Meta:
        ordering = ["nom"]

    def __str__(self):
        return self.nom


class Verification(models.Model):
    site = models.ForeignKey(Site, on_delete=models.CASCADE, related_name="verifications")
    date = models.DateTimeField(auto_now_add=True, db_index=True)
    ok = models.BooleanField()
    code_http = models.PositiveSmallIntegerField("code HTTP", null=True)
    temps_ms = models.PositiveIntegerField("temps (ms)", null=True)
    certificat_expire_le = models.DateField("certificat expire le", null=True)
    erreur = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["-date"]
        verbose_name = "vérification"

    def __str__(self):
        return f"{self.site} : {'ok' if self.ok else 'en panne'}"
