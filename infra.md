# Infrastructure de test SysAdmin AI

Serveur Linux de test sur lequel l'agent IA s'exécute et agit.

## Machine virtuelle
- Ubuntu Server 26.04.1 LTS sous VMware (VM `srv-sysadmin`)
- Accès distant via OpenSSH (testé depuis PowerShell Windows)
- Serveur web nginx installé et testé (arrêt / relance du service)

## Pare-feu (ufw)
- Autorise SSH et Nginx HTTP
- Blocage d'une IP testé avec `ufw insert 1 deny`

## Compte `agent` (moindre privilège)
- Compte dédié, sans droits sudo généraux
- Membre du groupe `adm` pour lire les logs (nginx, SSH)
- Règle sudoers limitée à deux actions : relancer nginx et bloquer une IP via ufw
- Toute autre commande privilégiée est refusée

## Logs
- Lecture des logs nginx et SSH pour détecter les anomalies
- Échecs de connexion SSH simulés pour les tests
