# Frontend

Interface React 19 + TypeScript construite avec Vite, Tailwind CSS et Lucide.
Les pages d'alertes, ressources et paramètres existantes sont conservées.
L'écran Ressources utilise les endpoints Data pour afficher les mesures persistées,
le débit réseau, l'historique, les anomalies, le risque et l'état du collecteur.

## Dépendances et lancement

Prérequis : Node.js 24+, npm et le backend démarré. Depuis `frontend/` :

```powershell
npm ci
npm run dev
```

Le proxy `/api` cible `http://127.0.0.1:8000` en local. Il lit le jeton depuis
`.env` racine au niveau du serveur Vite ; ne préfixez pas le jeton par `VITE_`.
Dans Compose, `NODEX_BACKEND_URL=http://backend:8000` configure le proxy
interne au réseau Docker.

## Scripts

- `npm run build` : vérification TypeScript et build Vite.
- `npm run lint` : Oxlint.
- `npm run preview` : aperçu du build local.

Le conteneur utilise le serveur Vite pour le hackathon ; il s'agit d'un serveur
de développement, pas d'un déploiement production.
