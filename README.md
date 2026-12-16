# SysAdmin AI

Agent IA qui aide les administrateurs système à trier les alertes, comprendre
les incidents et agir plus vite, en gardant le contrôle.

Projet du Hackathon Agents IA 2026 (Tech Galsen x AMEA), ISI Siège.

## Le problème
Les administrateurs système reçoivent beaucoup d'alertes, difficiles à analyser
et à prioriser.

## Fonctionnalités prévues
- [ ] Regrouper les alertes similaires
- [ ] Détecter les comportements suspects
- [ ] Classer les incidents : critique, moyen, faible
- [ ] Expliquer chaque incident en français
- [ ] Proposer une action, exécutée seulement après validation humaine
- [ ] Envoyer une notification Telegram

## Architecture
Journaux -> Sentinelle -> Analyste -> Opérateur -> Validation humaine -> Exécution -> Vérification

## Technologies
Python, API Groq, Ubuntu Server (VMware), SSH. Plan B hors-ligne : Ollama.

## Installation
À compléter dès que le premier prototype fonctionne.

1. Cloner le dépôt
2. Copier `.env.exemple` en `.env` et ajouter sa clé API
3. Installer les dépendances : `pip install -r requirements.txt`

## Équipe
| Membre | Rôle |
|---|---|
| Mamadou Racine Ba (L3 Data) | Capitaine, backend et agents IA |
| Bamba Diouf (L2 IAGE) | Interface et Telegram |
| Ababacar Fall (L2 Réseaux) | Serveur et actions |
| Fatou Fall Sarr (L1 Cybersécurité) | Sécurité, terrain, présentation |

## Sécurité
Aucune clé API ni donnée personnelle réelle dans ce dépôt.
Les journaux de démonstration sont fictifs.