# Mini-console de surveillance

Une page web pour programmer la vérification de sites, des workers répartis sur plusieurs machines pour l'exécuter, et un e-mail quand un site tombe.

Projet de lab réalisé sur Proxmox, avec trois VM Debian 13.

## Architecture

```mermaid
flowchart TB
    web["<b>Django Admin</b><br/>sites, planning, historique"]
    db[("<b>PostgreSQL</b><br/>données")]
    beat["<b>Celery Beat</b><br/>horloge"]
    mq["<b>RabbitMQ</b><br/>file de tâches"]
    w1["<b>2 workers</b><br/>VM console"]
    w2["<b>1 worker</b><br/>VM worker"]
    mail["<b>E-mail d'alerte</b><br/>après 3 échecs"]

    web <--> db
    db -- planning --> beat
    web -- vérifier maintenant --> mq
    beat -- tâches --> mq
    mq --> w1
    mq --> w2
    w1 -- résultats --> db
    w2 -- résultats --> db
    w1 -.-> mail
    w2 -.-> mail
```

Tout tourne sur la VM console, sauf un worker placé sur une deuxième machine. La troisième VM lance Ansible.

| Composant | Rôle |
|---|---|
| Django Admin | gérer les sites, le planning et consulter l'historique |
| Celery Beat | déclencher les vérifications à l'heure prévue |
| RabbitMQ | garder les tâches jusqu'à ce qu'un worker les prenne |
| Workers Celery | vérifier les sites et enregistrer les résultats |
| PostgreSQL | conserver les sites, le planning et l'historique |
| Ansible | installer et mettre à jour l'ensemble |

## Fonctionnalités

- Vérification du code HTTP, du temps de réponse et de la date d'expiration du certificat
- Fréquence modifiable depuis la page, sans redémarrage
- Alerte au 3e échec de suite, puis un second e-mail au retour du site
- Workers ajoutables sur d'autres machines
- Déploiement idempotent : relancer le playbook donne `changed=0`

## Essayer sur une seule machine

Prérequis : Docker avec Compose.

```bash
cp .env.example .env                                  # puis remplacer chaque « a-changer »
sed -i 's/192.168.100.60:/127.0.0.1:/' compose.yml    # ports accessibles en local seulement
docker compose up -d --build
docker compose exec web python manage.py createsuperuser
```

La page est sur <http://localhost:8000>. Pour programmer les vérifications, ajouter une tâche périodique avec `surveillance.tasks.verifier_sites_actifs`.

Les réglages d'e-mail sont facultatifs. Avec Gmail, il faut un [mot de passe d'application](https://myaccount.google.com/apppasswords), pas le mot de passe du compte.

## Déployer avec Ansible

Prérequis : deux machines Debian 13 (amd64) accessibles en SSH avec `sudo` sans mot de passe, et la collection `community.docker` sur la machine qui lance Ansible.

1. Adapter les adresses IP dans `ansible/inventaire.ini`, `compose.yml`, `worker-distant/compose.yml` et `pare-feu.sh`, puis faire un commit.
2. Créer un `.env` dans `~/mini-console` sur la machine console, à partir de `.env.example`.
3. Lancer :

```bash
cd ansible
./creer-vault.sh utilisateur@adresse-console          # chiffre les secrets du .env
ansible-playbook deployer.yml --ask-vault-pass
```

Le playbook installe Docker et le pare-feu, construit l'image, met à jour les tables et démarre les services. L'image porte le numéro du commit : toutes les machines exécutent la même version.

## Sécurité

- Aucun secret dans Git : `.env` et le coffre Ansible Vault sont exclus.
- La page et l'interface RabbitMQ n'écoutent que sur `127.0.0.1` ; on y accède par un tunnel SSH.
- Les ports de RabbitMQ et de PostgreSQL ne sont ouverts qu'à la VM worker. Les règles sont dans la chaîne `DOCKER-USER`, car Docker contourne les règles de pare-feu habituelles.
- Les conteneurs de l'application ne tournent pas en root.

## Ce que j'ai testé

| Test | Résultat |
|---|---|
| Arrêter le worker et envoyer 3 tâches | elles attendent dans la file, puis sont traitées au retour |
| Supprimer et recréer les conteneurs | l'historique et le planning sont conservés |
| Arrêter les workers de la console | la VM worker continue seule |
| Se connecter aux ports 5672 et 5432 depuis une autre VM | bloqué |
| Arrêter un vrai serveur Apache, puis le relancer | un e-mail de panne, un e-mail de retour |
| Relancer le playbook | `changed=0` |

## Limites connues

- La VM console est un point unique de panne : elle héberge RabbitMQ, PostgreSQL et Beat.
- La base n'est pas sauvegardée.
- Les échanges entre les VM ne sont pas chiffrés : à réserver à un réseau privé.
- L'historique n'est jamais purgé.
- Une tâche en cours peut être perdue si son worker plante.

## Organisation du code

```text
console/          réglages Django et Celery
surveillance/     modèles, page d'administration, tâches et vérification
worker-distant/   Compose du worker sur l'autre machine
ansible/          playbook, inventaire et modèles
pare-feu.sh       règles DOCKER-USER
```
