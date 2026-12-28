#!/bin/sh
# Seule la VM 611 peut joindre RabbitMQ (5672) et PostgreSQL (5432)
set -e
iptables -N DOCKER-USER 2>/dev/null || true
for port in 5672 5432; do
    regle="-i eth0 -p tcp -m conntrack --ctorigdstport $port ! -s 192.168.100.61 -j DROP"
    iptables -C DOCKER-USER $regle 2>/dev/null || iptables -I DOCKER-USER $regle
done
