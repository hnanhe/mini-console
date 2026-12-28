#!/bin/bash
# Lit les secrets du .env de la console et les chiffre, sans les ecrire en clair
set -euo pipefail
cd "$(dirname "$0")"
sortie=group_vars/all/vault.yml
[ ! -e "$sortie" ] || { echo "$sortie existe deja : supprime-le d'abord pour le refaire."; exit 1; }
contenu=$(ssh "${1:-hyna@192.168.100.60}" "cat ${2:-mini-console/.env}" | python3 -c '
import json, sys
s = dict(l.rstrip("\n").split("=", 1) for l in sys.stdin if "=" in l)
print("secrets:")
for cle in ["RABBITMQ_USER", "RABBITMQ_PASSWORD", "POSTGRES_PASSWORD", "DJANGO_SECRET_KEY",
            "EMAIL_HOST_USER", "EMAIL_HOST_PASSWORD", "ALERTE_DESTINATAIRE"]:
    print(f"  {cle}: {json.dumps(s[cle])}")')
printf '%s\n' "$contenu" | ansible-vault encrypt --output "$sortie" -
echo "Secrets chiffres dans $sortie"
