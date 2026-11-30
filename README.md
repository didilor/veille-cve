# 🛰️ Veille cybersécurité automatisée pour équipes IT / SOC

Script Python qui envoie chaque matin un résumé de l'actualité cyber sur **Telegram** et **Microsoft Teams**, sans aucune action manuelle : alertes CERT-FR, CVE critiques, menaces, fuites de données, RGPD.

**Contexte** : je l'ai créé pendant mon alternance à la DSI d'une collectivité territoriale, dans le cadre de mon dossier de veille technologique. L'objectif : ne plus rater une alerte CERT-FR ou une CVE critique, et partager l'information avec l'équipe là où elle travaille déjà (Teams). L'outil s'adapte à n'importe quelle organisation en modifiant la liste des sources.

---

## ⚙️ Fonctionnement

```
GitHub Actions (tous les jours, réception le matin)
        │
        ▼
  veille_cve.py ──► collecte des sources (RSS, API)
        │
        ├──► traduction automatique en français (CVE, actus EN)
        │
        ├──► Telegram (bot)
        └──► Microsoft Teams (webhook)
```

- **Planification** : workflow GitHub Actions (`cron`) + lancement manuel possible (`workflow_dispatch`)
- **Traduction** : Google Traduction, avec MyMemory en secours (Google bloque souvent les serveurs GitHub)
- **Aucun serveur** à maintenir : tout tourne sur les runners GitHub
- **Tolérance aux pannes** : si une source ne répond pas, un message « source temporairement indisponible » est envoyé et le script continue avec les suivantes

---

## 📡 Sources surveillées

| Catégorie | Source | Contenu |
|---|---|---|
| Alertes officielles | CERT-FR (avis) | 5 derniers avis de sécurité |
| Actualité ANSSI | CERT-FR (actualités) | 5 dernières publications |
| Collectivités / grand public | Cybermalveillance.gouv.fr | Dernières alertes |
| Vulnérabilités | NVD (NIST) – API v2 | CVE **critiques** (CVSS v3) publiées depuis la veille, traduites |
| Menaces | The Hacker News | Dernières actus malwares / attaques, traduites |
| Fuites de données | Have I Been Pwned | 3 dernières fuites ajoutées (nombre de comptes, date) |
| Fuites françaises | bonjourlafuite.eu.org | Dernières fuites concernant la France |
| Fuites françaises | frenchbreaches.com | Lien vers les dernières compromissions |
| RGPD | CNIL | Dernières publications |

---

## 🧰 Technologies

- **Python 3.11** (bibliothèque standard : `urllib`, `xml.etree`, `json`, `re`)
- **deep-translator** pour la traduction EN → FR
- **GitHub Actions** pour l'automatisation
- **API Telegram Bot** et **webhook Teams** pour la diffusion

---

## 🚀 Installation

1. Forker ce dépôt
2. Créer un bot Telegram (via @BotFather) et récupérer son jeton et l'identifiant du chat
3. (Optionnel) Créer un webhook entrant dans un canal Teams
4. Dans **Settings → Secrets and variables → Actions**, ajouter :

| Secret | Description |
|---|---|
| `TOKEN` | Jeton du bot Telegram |
| `CHAT_ID` | Identifiant du chat / canal Telegram |
| `TEAMS_URL` | URL du webhook Teams (optionnel) |

5. Lancer un premier test : **Actions → Veille CVE quotidienne → Run workflow**

Test en local :

```bash
pip install deep-translator
export TOKEN="..." CHAT_ID="..." TEAMS_URL="..."
python veille_cve.py
```

> 🔒 Aucun identifiant n'est stocké dans le code : tout passe par les secrets GitHub.

---

## 📈 Pistes d'amélioration

- [ ] Filtrer les CVE selon le parc réellement utilisé (Microsoft, Fortinet, VMware…)
- [ ] Éviter les doublons d'un jour à l'autre (mémoriser les alertes déjà envoyées)
- [ ] Ajouter le score CVSS et le lien NVD à chaque CVE
- [ ] Remonter les alertes critiques dans le SIEM du [SOC home lab](https://github.com/didilor/soc-home-lab)

---

## 🔗 Autres projets

- [soc-home-lab](https://github.com/didilor/soc-home-lab) – Lab SOC : AD, Wazuh, OPNsense/Suricata, TheHive, scénarios d'attaque
- [zero-trust-lab](https://github.com/didilor/zero-trust-lab) – Lab Zero Trust : PKI, Keycloak OIDC + MFA, reverse proxy, haute disponibilité
