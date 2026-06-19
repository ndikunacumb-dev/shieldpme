# 🛡️ ShieldPME

**Plateforme de cybersécurité tout-en-un pour les PME.** ShieldPME aide les petites et moyennes entreprises à évaluer, améliorer et documenter leur posture de sécurité : audit, conformité, simulation d'hameçonnage, surveillance des fuites de données, analyse de journaux et génération de politiques — le tout dans une interface web simple, trilingue (français, anglais, espagnol).

> Application web full-stack développée avec Flask. Architecture multi-locataire (comptes entreprises + console d'administration), analyses assistées par IA et facturation par abonnement.

---

## ✨ Fonctionnalités

| Module | Description |
|--------|-------------|
| 🔐 **Authentification** | Comptes entreprises et administrateurs, mots de passe hachés (bcrypt), limitation du taux de tentatives et journalisation des connexions. |
| 📊 **Tableau de bord** | Vue d'ensemble de la posture de sécurité et du score de risque de l'entreprise. |
| 📋 **Audit de sécurité** | Questionnaire d'audit guidé qui produit un rapport et un score de risque. |
| 🎣 **Simulation d'hameçonnage** | Création de campagnes de phishing de sensibilisation et suivi des résultats. |
| 🔎 **Surveillance des fuites** | Diagnostic et surveillance des fuites de données (intégration HaveIBeenPwned). |
| ✅ **Conformité** | Listes de vérification et documents de conformité (ex. protection des renseignements personnels). |
| 📈 **Analyse de journaux** | Téléversement de journaux et analyse assistée par IA pour repérer les anomalies. |
| 📝 **Générateur de politiques** | Génération automatique de politiques de sécurité prêtes à l'emploi. |
| 🧮 **Score de risque** | Calcul d'un indice de risque agrégé à partir des modules. |
| 📄 **Exports** | Export des données et rapports en PDF (reportlab) et CSV / Word. |
| 💳 **Facturation** | Abonnements et plans (Stripe), verrouillage des fonctionnalités selon le plan. |
| 🛠️ **Console d'administration** | Gestion des entreprises, des administrateurs et surveillance globale. |
| 🌐 **Multilingue** | Interface en français, anglais et espagnol (i18n). |

---

## 🧰 Stack technique

- **Backend :** Python, Flask 3, Flask-Login, Flask-SQLAlchemy, Flask-Limiter
- **Base de données :** SQLite (développement) · PostgreSQL (production, via `psycopg2`)
- **Sécurité :** bcrypt (hachage des mots de passe), limitation de débit, secrets isolés dans `.env`
- **IA :** API Anthropic (Claude) pour les modules d'analyse
- **Intégrations :** Stripe (paiements), HaveIBeenPwned (fuites), SendGrid / Gmail (courriels)
- **Documents :** reportlab (PDF), python-docx (Word)
- **Déploiement :** Gunicorn
- **Fuseau horaire :** Amérique/Montréal

---

## 🚀 Démarrage rapide

### 1. Prérequis
- Python 3.11 ou plus récent
- `pip` et `venv`

### 2. Installation
```bash
# Cloner le dépôt
git clone https://github.com/VOTRE_UTILISATEUR/shieldpme.git
cd shieldpme

# Créer et activer un environnement virtuel
python -m venv venv
source venv/bin/activate        # Windows : venv\Scripts\activate

# Installer les dépendances
pip install -r requirements.txt
```

### 3. Configuration
Copiez le modèle d'environnement, puis remplissez vos propres valeurs :
```bash
cp .env.example .env            # Windows : copy .env.example .env
```
Générez une clé secrète Flask solide :
```bash
python -c "import secrets; print(secrets.token_hex(32))"
```
Collez le résultat dans `FLASK_SECRET_KEY` du fichier `.env`.

> ⚠️ **Le fichier `.env` n'est jamais versionné** (il est dans le `.gitignore`). Ne partagez jamais vos vraies clés.

### 4. Créer un compte administrateur
```bash
python creer_admin.py
```

### 5. Lancer l'application
```bash
flask --app app run --debug
# ou
python app.py
```
Ouvrez **http://localhost:5000**

---

## 🔑 Variables d'environnement

Toutes les clés sont chargées depuis `.env` (voir `.env.example`). **Aucune valeur réelle n'est incluse dans ce dépôt.**

| Variable | Requis | Description |
|----------|:------:|-------------|
| `FLASK_SECRET_KEY` | ✅ | Clé de signature des sessions (≥ 32 caractères aléatoires). |
| `DATABASE_URL` | ✅ | URL de la base (SQLite en local, PostgreSQL en production). |
| `ANTHROPIC_API_KEY` | ✅ | Clé API Anthropic (Claude) pour les modules d'analyse. |
| `GMAIL_ADDRESS` / `GMAIL_APP_PASSWORD` | ⛅ | Envoi de rapports par courriel via Gmail (optionnel). |
| `SENDGRID_API_KEY` | ⛅ | Alternative d'envoi de courriels (optionnel). |
| `HIBP_API_KEY` | ⛅ | Clé HaveIBeenPwned pour le module de fuites (optionnel). |
| `STRIPE_SECRET_KEY` / `STRIPE_PUBLISHABLE_KEY` / `STRIPE_WEBHOOK_SECRET` | ⛅ | Paiements Stripe (mode démo si absent). |
| `STRIPE_PRICE_PME` / `STRIPE_PRICE_PRO` | ⛅ | Identifiants de prix des abonnements Stripe. |
| `BASE_URL` | ⛅ | URL publique de l'application. |
| `ADMIN_EMAIL` | ⛅ | Courriel de l'administrateur. |

✅ requis · ⛅ optionnel (la fonctionnalité associée se désactive proprement si la clé est absente)

---

## 📁 Structure du projet

```
shieldpme_clean/
├── app.py                 # Factory create_app() + enregistrement des blueprints
├── config.py              # Configuration (lit toutes les clés depuis .env)
├── creer_admin.py         # Script de création d'un administrateur
├── database/              # Modèles SQLAlchemy + utilitaires (fuseau horaire)
├── modules/               # Logique métier (audit, leaks, phishing, policy, IA…)
├── routes/                # Blueprints Flask (auth, dashboard, billing, admin…)
├── templates/             # Vues HTML (Jinja2)
├── static/                # CSS / JS
├── translations/          # fr.json · en.json · es.json (i18n)
├── requirements.txt
├── .env.example           # Modèle de configuration (sans secrets)
├── .gitignore
├── README.md

```

---

## ☁️ Déploiement

Prêt pour un hébergeur cloud (Render, Railway, Heroku…) :
- serveur de production **Gunicorn** : `gunicorn app:app`
- base **PostgreSQL** via `DATABASE_URL`
- définir toutes les variables d'environnement sur l'hébergeur (jamais dans le code)

---

## 🔒 Sécurité

- Mots de passe **hachés avec bcrypt** (jamais stockés en clair).
- **Limitation de débit** sur les routes sensibles (Flask-Limiter) et journalisation des tentatives de connexion.
- Séparation des rôles **entreprise / administrateur**.
- Tous les **secrets isolés dans `.env`** (exclu du dépôt par `.gitignore`).

---

## 📌 Statut & avertissement

Projet personnel développé à des fins d'apprentissage et de portfolio. Les intégrations tierces (Stripe, HaveIBeenPwned, Anthropic, Gmail) nécessitent vos propres clés. À utiliser dans un cadre légal et éthique uniquement.

## 👤 Auteur

**Mechac Banzolako Ndikuna** — Montréal, QC
Étudiant en cybersécurité · orienté gouvernance, risque et conformité (GRC).

---

*ShieldPME — protéger les PME, une bonne pratique à la fois.*
