# SysAdmin AI - Collecteur réseau

## Présentation

Ce projet collecte les informations réseau d'une machine Linux
et génère un rapport au format JSON.

## Fichiers

- network_collector.py : collecteur réseau Python.
- requirements.txt : dépendances Python.
- network_status.json : exemple de résultat.
- dns_failure.json : exemple de panne DNS.
- layer3_failure.json : exemple de panne réseau.
- performance_failure.json : exemple de problème de performance.

## Installation

Installer Python et pip :

sudo apt update
sudo apt install python3 python3-pip iputils-ping iproute2

Installer la dépendance :

pip3 install -r requirements.txt

## Exécution

Lancer le collecteur :

python3 network_collector.py

Le résultat est enregistré dans :

network_status.json

## Fonctionnalités

- Détection des interfaces réseau.
- Collecte des adresses IPv4.
- Détection de la passerelle par défaut.
- Test de connectivité WAN.
- Test de résolution DNS.
- Collecte des statistiques réseau.
- Génération d'un diagnostic JSON.

## Remarque

Les fichiers JSON de panne sont des exemples simplifiés.
Le collecteur ne réalise pas de réparation automatique.