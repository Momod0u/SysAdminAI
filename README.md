# SysAdmin AI

Assistant IA d'administration système : il lit les journaux d'un serveur Ubuntu, détecte les pannes et les attaques, explique l'incident en français avec ses preuves, propose une réparation, puis l'exécute **seulement après validation humaine** et vérifie le résultat.

Projet du Hackathon Agents IA 2026 (Tech Galsen x AMEA), ISI Siège. Équipe G9TXDTY2.

## Le problème

Un administrateur perd du temps à lire les journaux d'un serveur pour trouver la cause d'une panne ou d'une attaque.

<!-- Validation terrain (entretien avec un technicien à Dakar) : à compléter par Fatou -->

## Comment ça marche

```
Journaux ─► Sentinelle ─► Analyste ─► Opérateur ─► Humain (Exécuter / Refuser)
 (VM, SSH)   regroupe     gravité     propose       │
                          + explication  une action   ▼
                                       autorisée   Exécuteur ─► vérification ─► Historique
```

| Étape | Rôle | IA ? |
|---|---|---|
| Sentinelle | Regroupe les échecs SSH par adresse IP, détecte l'arrêt de Nginx | Non |
| Analyste | Calcule la gravité par règles, rédige l'explication | Seulement deux phrases d'hypothèse, avec une phrase de secours |
| Opérateur | Propose UNE action d'une liste blanche. N'exécute rien | Non |
| Humain | Valide (Exécuter puis Confirmer) ou refuse | — |
| Exécuteur | Construit lui-même la commande, l'exécute, vérifie le résultat | Non |
| Historique | Enregistre chaque décision (SQLite) | — |

Un assistant (chat, modèle `openai/gpt-oss-20b` via Groq) répond aux questions sur les incidents. Il n'a que des outils de **lecture** : il ne peut rien exécuter.

Sur la VM, le service `surveillance.py` tourne en continu : il détecte et propose, il n'exécute jamais.

### Gravité

| Situation | Gravité |
|---|---|
| Nginx arrêté | Critique |
| 20 échecs SSH ou plus depuis une IP en 10 minutes | Critique |
| 5 à 19 échecs | Moyen |
| Moins de 5 échecs | Faible |
| Connexion réussie après 3 échecs ou plus | Critique |

Diagnostic réseau (DNS, performances, IP et routage) : le collecteur produit un rapport lu par la page Diagnostic. Les alertes de latence, de pertes, de CPU et de RAM sont des conseils, sans commande.

## Ce qui est prouvé et ce qui ne l'est pas

| Élément | État |
|---|---|
| Détection, gravité et proposition sur les journaux de test (tri de 100 lignes, force brute SSH) | Testé |
| Ligne piégée dans un journal (fausse instruction) ignorée | Testé |
| Lecture des vrais journaux de la VM dans l'interface | Testé |
| Réparation réelle de Nginx depuis l'interface | Testé |
| Réparation réelle du DNS depuis l'interface (panne provoquée sur la VM) | Testé |
| Alerte de lenteur (latence) de bout en bout : VM, surveillance, interface | Testé |
| Page Diagnostic avec les mesures réelles de la VM | Testé |
| Assistant branché à l'agent (lecture seule) | Testé |
| Blocage d'IP avec UFW | **Simulé** |
| Notifications Telegram | **Non fait** |
| Fonctionnement sans Internet (détection et explications de secours) | À tester |
| Modules `reseau_ip.py` et collecteur de Bamba : présents, non branchés au service | Non branchés |

## Sécurité

- Seules 3 actions sont autorisées : redémarrer Nginx, réparer le DNS (deux commandes fixes) et bloquer une IP. Tout le reste est refusé.
- L'exécuteur construit la commande lui-même : aucun texte reçu (journal, IA, interface) n'est jamais exécuté.
- Toute modification passe par une validation humaine.
- Mode **SIMULATION par défaut** : rien n'est exécuté tant que `MODE_EXECUTION=REEL` n'est pas écrit dans `.env`. Le blocage d'IP reste simulé même en mode réel.
- Compte SSH dédié, sans accès root, avec `sudo` limité à des commandes exactes.
- Le contenu d'un journal est traité comme une donnée, jamais comme un ordre. Les noms de compte venant des journaux sont nettoyés.
- Les adresses locales et celles du réseau d'administration (Tailscale) ne peuvent pas être bloquées.
- Clés et mots de passe restent dans `.env`, qui n'est jamais envoyé sur GitHub.
- Données de test fictives et anonymisées.

## Installation

Prérequis : Python 3.10 ou plus, et une clé gratuite sur [console.groq.com](https://console.groq.com/keys).

```bash
git clone https://github.com/Momod0u/SysAdminAI.git
cd SysAdminAI
python -m venv .venv
.venv\Scripts\activate          # Linux / macOS : source .venv/bin/activate
pip install -r requirements.txt
copy .env.exemple .env          # Linux / macOS : cp .env.exemple .env
```

Ouvrez `.env` et renseignez au minimum `GROQ_API_KEY`. Laissez `MODE_EXECUTION=SIMULATION`.

## Lancer

```bash
streamlit run app.py --server.address localhost
```

Puis ouvrez http://localhost:8501. Pages : Tableau de bord, Diagnostic, Sécurité, Assistant, Rapports.

### Sans la VM (fichiers de test)

PowerShell :

```powershell
$env:FICHIER_LOGS="tests/scenario1_logs_melanges_100_lignes.log"   # 100 lignes mélangées
streamlit run app.py --server.address localhost
```

Autres fichiers : `tests/piege_injection.log` (log piégé), `tests/nginx_arret_manuel.log` (Nginx arrêté).

### Avec la VM

Mettez `FICHIER_LOGS=VM` dans `.env`, avec l'adresse, l'utilisateur et le mot de passe de la VM (voir `.env.exemple`). La mise en place du serveur est décrite dans `infra.md`.

Pour le diagnostic réseau : `python collecter_rapport.py agent@ADRESSE_DE_LA_VM`.

## Tests

```bash
python -m pytest -q tests
```

## Structure

```
app.py, network_view.py, report.py   interface Streamlit
pont.py                              lien entre l'interface et le backend
agent.py, outils.py, incidents.py    assistant (Groq, outils en lecture seule)
executeur.py, historique.py          exécution validée, vérification, journal SQLite
modules/                             sentinelle, analyste, opérateur, modules réseau
surveillance.py                      service de surveillance sur la VM
collecter_rapport.py, collecteur_reseau/   mesures réseau
deploy/                              service systemd
tests/                               tests automatiques et journaux de test
```

## Équipe

| Membre | Rôle |
|---|---|
| Mamadou Racine Ba (L3 Data Science) | Capitaine, backend et agent IA |
| Ababacar Fall (L2 Réseaux) | Serveur, infrastructure et réparations |
| Bamba Diouf (L2 IAGE) | Collecteur réseau et première interface |
| Fatou Fall Sarr (L1 Cybersécurité) | Interface, sécurité et présentation |

## Captures d'écran

Ajoutez les images dans `docs/captures/`, puis retirez les commentaires :

<!-- ![Page Sécurité](docs/captures/securite.png) -->
<!-- ![Page Diagnostic](docs/captures/diagnostic.png) -->
<!-- ![Assistant](docs/captures/assistant.png) -->

## Perspectives

- Blocage d'IP réel avec UFW.
- Alertes et validation par Telegram.
- Modèle de secours et mode hors ligne complet.
- Wazuh comme source de journaux, et mesures CPU et mémoire.
