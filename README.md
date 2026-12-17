# TaskFlow — Plateforme de gestion de projets

Application web complète de gestion de projets inspirée de **Trello / Asana** :
tableau Kanban glisser-déposer, projets, équipes, tâches, commentaires,
pièces jointes, notifications, calendrier, tableau de bord, rapports et
exports **Excel / PDF**.

> Projet réalisé pour une soutenance universitaire — code et nommage des
> champs en anglais, interface et documentation en français.

---

## 1. Fonctionnalités

| Module | Ce qui est réellement fonctionnel |
| --- | --- |
| **Authentification** | Inscription, connexion (par email), déconnexion, profil, changement de mot de passe, mot de passe visible/masqué, indicateur de robustesse |
| **Rôles** | `ADMIN` (tout voir), `PM` (ses projets), `MEMBER` (ses tâches et projets auxquels il appartient) |
| **Projets** | CRUD, statut, priorité, échéance, progression calculée, ajout/retrait de membres |
| **Équipes** | CRUD, leader, membres |
| **Tâches** | CRUD, statut, priorité, dates, estimation/réel des heures, assignation |
| **Kanban** | 4 colonnes, **drag & drop** réel (endpoint AJAX), compteurs |
| **Commentaires** | Ajout sur une page de tâche + notification à l'assigné |
| **Pièces jointes** | Upload (10 Mo max), téléchargement |
| **Notifications** | Cloche avec compteur réel, marquage individuel et global |
| **Calendrier** | FullCalendar v6 (fr), échéances de tâches colorées par priorité, deadlines de projets, événements manuels |
| **Tableau de bord** | Statistiques **réelles PostgreSQL** + graphiques Chart.js |
| **Recherche** | Recherche globale filtrée par permissions (projets, tâches, utilisateurs) |
| **Rapports** | KPIs, 2 graphiques, rapport projets, rapport tâches |
| **Exports** | **Excel (openpyxl)** et **PDF (reportlab)** avec les données de l'utilisateur |
| **Journal** | `ActivityLog` : créations, changements de statut, assignations, commentaires |
| **Assistant IA** | Chatbot **NVIDIA Nemotron** : questions en langage naturel sur vos projets/tâches/équipes, réponses calculées par Django sur vos données réelles, historique et suppression des conversations |

Aucun bouton décoratif : chaque lien, formulaire et bouton de l'interface est
rattaché à une vue réelle.

---

## 2. Prérequis

- **Python 3.10+**
- **PostgreSQL 14+** (l'application n'utilise **jamais SQLite**)
- `pip` et `venv`

---

## 3. Installation

### 3.1 Base de données PostgreSQL

```sql
CREATE DATABASE taskflow_db;
CREATE USER taskflow_user WITH PASSWORD 'votre_mot_de_passe';
ALTER ROLE taskflow_user CREATEDB;      -- nécessaire pour les tests Django
GRANT ALL PRIVILEGES ON DATABASE taskflow_db TO taskflow_user;
```

> Pour lancer la suite de tests, le compte doit pouvoir créer la base de test
> `test_taskflow_db` (`CREATEDB`).

### 3.2 Variables d'environnement

Copier `.env.example` vers **`.env`** puis renseigner les valeurs :

```env
SECRET_KEY=...
DEBUG=True
ALLOWED_HOSTS=127.0.0.1,localhost

DB_NAME=taskflow_db
DB_USER=taskflow_user
DB_PASSWORD=...
DB_HOST=127.0.0.1
DB_PORT=5432

# --- Assistant IA (optionnel, NVIDIA Nemotron) ---
NVIDIA_API_KEY=            # clé sur https://build.nvidia.com/models
NVIDIA_API_BASE=https://integrate.api.nvidia.com/v1
NVIDIA_MODEL=nvidia/nemotron-3.5-bolt-e4b
AI_TIMEOUT=30
AI_MAX_TOKENS=700
```

⚠️ Le fichier `.env` contient des identifiants : il est ignoré par `.gitignore`
et **ne doit jamais être commité**.

#### Assistant IA (configuration NVIDIA)

L'assistant fonctionne **sans clé** : la page `/assistant/` affiche alors un
bandeau expliquant précisément les variables manquantes et l'envoi renvoie une
erreur 503 explicite — **aucune réponse IA n'est jamais simulée**.

Pour activer les vraies réponses :

1. Créer une clé sur **https://build.nvidia.com/models** (bouton *Get API Key*).
2. La coller dans `.env` après `NVIDIA_API_KEY=` (sans espaces ni guillemets).
3. Vérifier que `NVIDIA_MODEL` existe bien dans votre catalogue NVIDIA
   (`GET https://integrate.api.nvidia.com/v1/models` liste les modèles
   accessibles à votre clé). Les modèles retirés du catalogue renvoient
   `HTTP 410`.
4. **Redémarrer le serveur** (le `.env` n'est lu qu'au démarrage).

La clé reste côté serveur : elle n'est jamais exposée au JavaScript. Tous les
appels partent de `chatbot/services/llm.py` (stdlib `urllib`, aucune
dépendance supplémentaire), avec gestion des erreurs 401/403/404/410/429/5xx,
timeout et réponse invalide.

### 3.3 Installation des dépendances

```powershell
cd C:\Projects\TaskFlow
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Dépendances : `Django 4.2`, `psycopg2-binary`, `python-dotenv`, `Pillow`,
`openpyxl`, `reportlab`.

### 3.4 Migrations et démarrage

```powershell
python manage.py migrate
python manage.py seed_demo          # données de démonstration (idempotent)
python manage.py runserver 127.0.0.1:8000
```

Application : **http://127.0.0.1:8000/**

---

## 4. Comptes de démonstration

`seed_demo` crée **10 utilisateurs, 3 équipes, 5 projets et 30 tâches**
(plus commentaires, notifications et événements de calendrier).

| Rôle | Email | Mot de passe |
| --- | --- | --- |
| Administrateur | `admin@taskflow.local` | `AdminTaskFlow2026!` |
| Chef de projet | `pm.marie@taskflow.local` | `TaskFlow2026!` |
| Chef de projet | `pm.thomas@taskflow.local` | `TaskFlow2026!` |
| Membre | `lucas.martin@taskflow.local` | `TaskFlow2026!` |
| Membre | `julie.roux@taskflow.local` | `TaskFlow2026!` |
| … | *(6 autres comptes MEMBERS)* | `TaskFlow2026!` |

Commandes utiles :

```powershell
python manage.py seed_demo           # idempotent : ne crée aucun doublon
python manage.py seed_demo --wipe    # supprime les données démo puis les régénère
```

---

## 5. Tests

```powershell
python manage.py test
```

**79 tests** couvrent : inscription/connexion/permissions, CRUD projets et
équipes, Kanban (changement de statut), commentaires, pièces jointes,
notifications, rapports et exports (`PK` / `%PDF`), calendrier (endpoint JSON),
tableau de bord, recherche, et **34 tests de l'assistant IA** (accès,
périmètre de données, détection des retards/urgences, charge de l'équipe,
historique et propriété des conversations, échecs API **mockés** — aucun
crédit consommé, rollback sans donnée orpheline, régression des pages
existantes).

```
Ran 79 tests in ~40s
OK
```

---

## 6. Architecture du projet

```
TaskFlow/
├── config/          # settings, URLs racines
├── accounts/        # utilisateur custom (email = identifiant), rôles, profil
├── teams/           # équipes + appartenance
├── projects/        # projets + ProjectMembership
├── tasks/           # tâches, Kanban, pièces jointes
├── comments/        # commentaires de tâches
├── notifications/   # notifications utilisateur
├── agenda/          # calendrier (FullCalendar v6)
├── chatbot/         # assistant IA (modèles, contexte ORM, client NVIDIA)
├── reports/         # statistiques et exports Excel / PDF
├── dashboard/       # point d'entrée /dashboard/ → tableau de bord
├── core/            # landing, dashboard, recherche, seed_demo, ActivityLog
├── templates/       # base_public / base_app + templates par module
├── static/css/      # premium.css (design system)
├── .env             # identifiants (jamais commités)
└── requirements.txt
```

### Principales URLs

| URL | Description |
| --- | --- |
| `/` | Landing publique (anonyme) / tableau de bord (connecté) |
| `/accounts/login/`, `/accounts/register/`, `/accounts/profile/` | Authentification et profil |
| `/tasks/board/` | Kanban glisser-déposer |
| `/tasks/`, `/tasks/<id>/` | Liste et détail (commentaires, pièces jointes) |
| `/projects/`, `/teams/` | Projets et équipes |
| `/agenda/`, `/agenda/events/` | Calendrier et flux JSON |
| `/reports/`, `/reports/projets/`, `/reports/taches/` | Rapports |
| `/reports/export/excel/`, `/reports/export/pdf/` | Exports |
| `/notifications/` | Centre de notifications |
| `/assistant/`, `/assistant/send/` | Assistant IA (page + endpoint JSON) |
| `/search/?q=...` | Recherche globale |
| `/admin/` | Administration Django |

---

## 7. Stack technique

- **Backend** : Django 4.2 (MVT), PostgreSQL 17
- **Frontend** : HTML5, CSS3 maison (`premium.css`), Bootstrap 5, Bootstrap Icons, Chart.js, FullCalendar 6
- **Exports** : openpyxl (xlsx), reportlab (pdf)
- **Design** : Navy / blanc / gris clair / accent Indigo, responsive (desktop + mobile)

---

## 8. Sécurité

- Mots de passe hachés (Django validators : longueur, casse, chiffres, symboles)
- CSRF sur tous les formulaires, `@login_required` sur les vues protégées
- Filtrage des données selon le rôle (aucune fuite inter-projets)
- `.env` et `media/` exclus du versionnement
#   T a s k F l o w  
 