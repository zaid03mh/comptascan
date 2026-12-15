#!/usr/bin/env bash
# Prépare une VM Ubuntu 22.04 (Oracle Cloud) pour ComptaScan. Idempotent : peut être relancé.
set -euo pipefail

wait_apt() {
  # Au premier démarrage, les mises à jour automatiques d'Ubuntu tiennent le verrou d'apt
  while sudo fuser /var/lib/dpkg/lock-frontend /var/lib/apt/lists/lock /var/lib/dpkg/lock >/dev/null 2>&1; do
    echo "   apt occupé, attente…"; sleep 10
  done
}

echo "== Docker"
wait_apt
if ! command -v docker >/dev/null 2>&1; then
  curl -fsSL https://get.docker.com | sudo sh
fi
sudo usermod -aG docker "$USER"

echo "== Pare-feu de la VM (les images Oracle rejettent tout sauf SSH par défaut)"
for port in 80 443; do
  if ! sudo iptables -C INPUT -p tcp --dport "$port" -m state --state NEW -j ACCEPT 2>/dev/null; then
    # Inséré avant la règle REJECT finale de l'image Oracle
    sudo iptables -I INPUT 5 -p tcp --dport "$port" -m state --state NEW -j ACCEPT
  fi
done
if command -v netfilter-persistent >/dev/null 2>&1; then
  sudo netfilter-persistent save
else
  wait_apt
  sudo DEBIAN_FRONTEND=noninteractive apt-get install -y iptables-persistent
  sudo netfilter-persistent save
fi

echo "== Swap (l'OCR et la construction des images sont gourmands en mémoire)"
if ! swapon --show | grep -q /swapfile; then
  sudo fallocate -l 4G /swapfile
  sudo chmod 600 /swapfile
  sudo mkswap /swapfile
  sudo swapon /swapfile
  echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab >/dev/null
fi

echo "== Mises à jour de sécurité automatiques"
wait_apt
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y unattended-upgrades openssl

echo "Serveur prêt."
