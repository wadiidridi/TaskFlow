# TaskFlow — Scénario complet de test FROM SCRATCH

> De « machine neuve » à « projet validé » : installation, démarrage,
> 22 scénarios de test manuels, tests de sécurité et régression finale.
> Durée totale estimée : **1 h 30** (installation 25 min + tests 65 min).

---

# BLOC A — INSTALLATION FROM SCRATCH (machine neuve)

## A1. Prérequis et vérifications

```powershell
python --version          # Python 3.10+
& "C:\Program Files\PostgreSQL\17\bin\psql.exe" --version   # PostgreSQL 14+
```

**Attendu :** Python ≥ 3.10, PostgreSQL ≥ 14. *(Ici : Python 3.10, PostgreSQL 17
— le port est le **5433**.)*

## A2. Création de la base de données

```powershell
& "C:\Program Files\PostgreSQL\17\bin\psql.exe" -h 127.0.0.1 -p 5433 -U taskflow_user -d postgres -c "CREATE DATABASE taskflow_db OWNER taskflow_user;"
```

> Si le compte `taskflow_user` n'existe pas encore, exécuter en premier (en
> tant que superutilisateur `postgres`) :
> ```sql
> CREATE USER taskflow_user WITH PASSWORD 'votre_mot_de_passe';
> ALTER ROLE taskflow_user CREATEDB;    -- obligatoire pour les tests Django
> GRANT ALL PRIVILEGES ON DATABASE taskflow_db TO taskflow_user;
> ```

**Attendu :** `CREATE DATABASE` sans erreur. **Jamais de SQLite** — vérifier
ensuite que `DB_NAME=taskflow_db` dans `.env`.

> 📍 **Sur cette machine (test from 0 du 14/12/2026)** : la base créée est
> **`taskflow_db_v3`** — commandes réellement exécutées :
> ```powershell
> & "C:\Program Files\PostgreSQL\17\bin\psql.exe" -h 127.0.0.1 -p 5433 -U taskflow_user -d postgres -c "CREATE DATABASE taskflow_db_v3;"
> # puis DB_NAME=taskflow_db_v3 dans .env, puis A5 (migrate + seed_demo)
> ```
> Les anciennes bases `taskflow_db` et `taskflow_db_v2` restent intactes
> (retour arrière = changer `DB_NAME` dans `.env`).

## A3. Récupération du projet + dépendances

```powershell
cd C:\Projects\TaskFlow
python -m venv .venv
C:\Projects\TaskFlow\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

**Attendu :** `Django 4.2`, `psycopg2-binary`, `python-dotenv`, `Pillow`,
`openpyxl`, `reportlab` installés (**aucune dépendance ajoutée pour
l'assistant IA** — il utilise la bibliothèque standard `urllib`).

## A4. Fichier `.env`

Copier `.env.example` vers `.env` puis renseigner :

```env
SECRET_KEY=cle-secrete-au-moins-50-caracteres
DEBUG=True
ALLOWED_HOSTS=127.0.0.1,localhost

DB_NAME=taskflow_db
DB_USER=taskflow_user
DB_PASSWORD=votre_mot_de_passe
DB_HOST=127.0.0.1
DB_PORT=5433

# --- Assistant IA (optionnel) ---
NVIDIA_API_KEY=            # https://build.nvidia.com/models
NVIDIA_API_BASE=https://integrate.api.nvidia.com/v1
NVIDIA_MODEL=nvidia/nemotron-3.5-bolt-e4b
AI_TIMEOUT=30
AI_MAX_TOKENS=700
```

**Attendu :** le fichier n'est **jamais commité** (`.gitignore`), la clé IA ne
figure **jamais** dans le HTML/JS.

## A5. Migrations et données de démonstration

```powershell
C:\Projects\TaskFlow\.venv\Scripts\python.exe manage.py migrate
C:\Projects\TaskFlow\.venv\Scripts\python.exe manage.py seed_demo
```

**Attendu :**
- `migrate` : `Applying ... OK` pour toutes les apps → **22 tables**
  (`SELECT count(*) FROM pg_tables WHERE schemaname='public';` → 22)
- `seed_demo` : 10 utilisateurs, 3 équipes, **5 projets, 30 tâches**,
  commentaires, notifications, événements — et **idempotent** (relancer ne
  crée aucun doublon)

## A6. Démarrage et première vérification

```powershell
C:\Projects\TaskFlow\.venv\Scripts\python.exe manage.py check
Start-Process -FilePath "C:\Projects\TaskFlow\.venv\Scripts\python.exe" -ArgumentList "manage.py","runserver","127.0.0.1:8000" -WindowStyle Hidden -WorkingDirectory "C:\Projects\TaskFlow"
Invoke-WebRequest -Uri "http://127.0.0.1:8000/" -UseBasicParsing -TimeoutSec 10 | Select-Object StatusCode
```

**Attendu :** `System check identified no issues (0 silenced)` puis `200`.

## A7. Tests automatisés (IA mockée — 0 crédit consommé)

```powershell
C:\Projects\TaskFlow\.venv\Scripts\python.exe manage.py test
```

**Attendu :** `Ran 79 tests ... OK` *(34 pour l'assistant IA + 45 existants)*.

---

# BLOC B — SCÉNARIOS DE TEST MANUELS

**Comptes :** `admin@taskflow.local` / `AdminTaskFlow2026!` ·
`pm.marie@taskflow.local` / `TaskFlow2026!` · `lucas.martin@taskflow.local` / `TaskFlow2026!`
*(login par email, champ `username`)*

---

### S01 — Landing publique (anonyme)
- **Étapes :** naviguer sur `http://127.0.0.1:8000/` sans être connecté
- **Attendu :** landing publique (présentation, pricing, à-propos, footer),
  boutons Connexion/Inscription **fonctionnels**, **0 lien mort**, redirection
  de `/dashboard/` vers la landing

### S02 — Inscription
- **Étapes :** `/accounts/register/` → remplir (email valide, mot de passe
  robuste avec indicateur) → valider
- **Attendu :** création du compte, **redirection automatique vers le
  tableau de bord**, session active, mot de passe **haché** en base
  (jamais en clair)

### S03 — Connexion admin + œil du mot de passe
- **Étapes :** déconnexion → `/accounts/login/` → `admin@taskflow.local` /
  `AdminTaskFlow2026!` → cliquer l'œil avant d'envoyer
- **Attendu :** le mot de passe bascule visible/masqué, connexion OK,
  bandeau de bienvenue admin

### S04 — Tableau de bord (stats réelles)
- **Étapes :** `/` connecté en admin, comparer les KPIs avec la base :
  `C:\Projects\TaskFlow\.venv\Scripts\python.exe manage.py shell -c "from projects.models import Project; from tasks.models import Task; print(Project.objects.count(), Task.objects.count())"`
- **Attendu :** les chiffres affichés = chiffres de la base **exactement**,
  graphiques Chart.js rendus (aucun bloc vide)

### S05 — Périmètre PM (marie)
- **Étapes :** déconnexion → login `pm.marie@taskflow.local` → ouvrir
  `/projects/` et `/tasks/`
- **Attendu :** elle ne voit que **ses projets** (membre ou chef de projet) —
  aucun projet des autres PM ni projet auquel elle n'appartient pas

### S06 — Périmètre MEMBER (lucas)
- **Étapes :** login `lucas.martin@taskflow.local` → `/projects/`,
  `/tasks/`, `/tasks/board/`
- **Attendu :** uniquement ses tâches + projets dont il est membre ; les
  projets étrangers ne sont pas listés

### S07 — Refus d'accès admin
- **Étapes :** en lucas, taper directement `http://127.0.0.1:8000/admin/`
- **Attendu :** accès **refusé** (page de connexion admin ou 403/redirect) —
  jamais l'interface d'administration

### S08 — Création de projet (le créateur devient chef de projet)
- **Étapes :** login marie → `/projects/` → **Nouveau projet** →
  « Projet Test Soutenance », statut Active, échéance proche → enregistrer
- **Attendu :** message de succès, redirection vers le détail,
  `project_manager` = **marie**, marie ajoutée en membership **MANAGER**,
  le projet apparaît dans sa liste

### S09 — Gestion des membres du projet
- **Étapes :** détail du projet → ajouter `lucas.martin` (rôle MEMBER) →
  retirer un membre
- **Attendu :** membre ajouté/retiré immédiatement ; lucas **voit
  maintenant** le projet dans sa liste (S06 revérifié)

### S10 — Édition projet & progression calculée
- **Étapes :** dans le projet, créer 2 tâches → passer 1 à « Terminé » →
  rafraîchir la page projet
- **Attendu :** barre de progression = **50 %** (calculée en base, pas
  saisie à la main) ; modification des champs du projet enregistrée

### S11 — CRUD équipes
- **Étapes :** `/teams/` → créer « Équipe Test » avec un leader + membres →
  éditer → supprimer si besoin
- **Attendu :** les 3 opérations fonctionnent, leader visible, membres
  assignables aux projets

### S12 — Création et assignation de tâche
- **Étapes :** `/tasks/` → Nouvelle tâche : titre, projet, échéance,
  priorité **Haute**, assignée à **lucas** → enregistrer
- **Attendu :** tâche créée, dans la liste filtrable, assignation enregistrée

### S13 — Kanban glisser-déposer
- **Étapes :** `/tasks/board/` → **glisser** la carte dans une autre colonne →
  rafraîchir la page
- **Attendu :** carte déplacée, **compteur de colonnes mis à jour**, le statut
  **persiste** après rafraîchissement (appel AJAX PUT), journal
  `ActivityLog` mis à jour

### S14 — Commentaires + notification
- **Étapes :** détail d'une tâche assignée à lucas → ajouter un
  commentaire → login **lucas** dans un autre navigateur/onglet → cloche
- **Attendu :** commentaire affiché (ordre chronologique) ; lucas a
  **+1 à la cloche** avec lien vers la tâche

### S15 — Pièces jointes
- **Étapes :** même page → uploader un fichier < 10 Mo → le télécharger →
  tenter un fichier > 10 Mo
- **Attendu :** upload OK + **téléchargement** qui rouvre le bon fichier ;
  fichier trop lourd **rejeté avec message explicite**

### S16 — Notifications (marquage)
- **Étapes :** `/notifications/` → « marquer comme lu » sur une
  notification → « tout marquer lu »
- **Attendu :** le compteur de la cloche **diminue puis passe à 0** ;
  les notifications restent consultables

### S17 — Agenda
- **Étapes :** `/agenda/` → vérifier la légende → cliquer un jour → créer
  un événement → rafraîchir → ouvrir `/agenda/events/`
- **Attendu :** calendrier **en français**, échéances de tâches colorées
  par priorité + deadlines de projets ; l'événement **persiste** ; le flux
  JSON est valide (tableau d'événements)

### S18 — Recherche globale filtrée
- **Étapes :** en marie, `/search/?q=<nom d'un projet auquel elle n'appartient pas>`
  puis `/search/?q=<nom de son projet>`
- **Attendu :** **aucun résultat** pour le projet étranger (pas de fuite de
  données), résultat pour le sien ; la recherche couvre projets, tâches et
  utilisateurs

### S19 — Rapports & exports
- **Étapes :** `/reports/` → `/reports/projets/` → `/reports/taches/` →
  **Export Excel** → **Export PDF**
- **Attendu :** KPIs + 2 graphiques + 2 rapports détaillés ; le `.xlsx`
  s'ouvre (en-tête binaire **`PK`**), le `.pdf` s'ouvre (en-tête **`%PDF`**),
  contenu = données de l'utilisateur connecté

### S20 — Assistant IA (scénario central) ⭐
- **Prérequis :** `NVIDIA_API_KEY` renseignée + serveur redémarré.
- **Étapes et attendu :**

| # | Étape | Attendu |
| --- | --- | --- |
| 20.1 | Ouvrir `/assistant/` | Page 200, **aucun bandeau** « non configuré », badge **En ligne**, 5 questions suggérées, historique à gauche |
| 20.2 | Cliquer « Quels projets sont en retard ? » | Bulle **user à droite** → indicateur de chargement (3 points) → **réponse IA à gauche**, scroll automatique |
| 20.3 | **Vérifier la réponse contre la base** | L'IA ne cite que des projets **réels et visibles** par le compte utilisé (aucune invention) |
| 20.4 | « Quelles sont mes tâches urgentes ? » en **marie** | Elle ne cite que **ses** tâches — test croisé : si la base a 5 tâches en retard mais 2 visibles par marie, elle ne doit citer que ces 2 |
| 20.5 | « Qui a le plus de tâches assignées ? » | Chiffres **cohérents avec le dashboard** (stat calculée par Django, pas par l'IA) |
| 20.6 | Nouvelle conversation → 2 questions consécutives | Historique se remplit, **titre = 1re question**, réponses contextuelles |
| 20.7 | Recharger la page puis rouvrir la conversation | Messages **persistés** (PostgreSQL) |
| 20.8 | Survol d'une conversation → poubelle → confirmer | Conversation **supprimée** de l'historique |
| 20.9 | Envoi d'une question > 2000 caractères | Rejet **400** avec message (validation serveur) |
| 20.10 | **Sécurité :** avec le compte lucas, envoyer un `conversation_id` de marie (PowerShell/curl) | **404** — jamais les données d'autrui |

**Test 20.10 (exemple PowerShell) :**
```powershell
# (depuis la session lucas, avec son jeton CSRF)
Invoke-WebRequest -Uri "http://127.0.0.1:8000/assistant/send/" -Method POST `
  -WebSession $session -ContentType "application/json" `
  -Headers @{"X-CSRFToken"=$csrf} `
  -Body '{"message":"test","conversation_id":1}' -UseBasicParsing
```

### S21 — Assistant sans clé API (aucune simulation)
- **Étapes :** vider `NVIDIA_API_KEY=` dans `.env` → `Stop-Process -Name python -Force` →
  relancer le serveur → `/assistant/` → envoyer une question
- **Attendu :** bandeau jaune **« Assistant IA non configuré »** listant
  `NVIDIA_API_KEY` ; l'envoi renvoie **HTTP 503** avec message explicite en
  français ; **aucune réponse IA fabriquée** ; **0 conversation orpheline**
  créée en base. *(Remettre la clé + redémarrer ensuite.)*

### S22 — Déconnexion & session
- **Étapes :** se déconnecter puis appuyer sur **Retour** du navigateur
- **Attendu :** redirection vers la landing/login, la page protégée
  **n'est plus affichée** (session détruite)

---

# BLOC C — TESTS DE SÉCURITÉ TRANSVERSAUX

| # | Test | Attendu |
| --- | --- | --- |
| C1 | Accès à `/tasks/`, `/projects/`, `/assistant/` **sans connexion** | redirection vers `/accounts/login/` (302) |
| C2 | Ouvrir la conversation / la tâche / le projet **d'un autre utilisateur** par URL directe | **404** ou message « accès refusé » — aucune donnée affichée |
| C3 | POST sans jeton CSRF | **403 Rejected** |
| C4 | Mot de passe en base | chiffré (jamais en clair dans `accounts_user`) |
| C5 | Source HTML/JS de `/assistant/` | **aucune trace de `NVIDIA_API_KEY`** |
| C6 | Remplacer manuellement `conversation_id` dans le formulaire | ignoré/vérifié **côté serveur** (404 si étranger) |

---

# BLOC D — RÉGRESSION FINALE (avant de dire « c'est terminé »)

```powershell
Stop-Process -Name python -Force
C:\Projects\TaskFlow\.venv\Scripts\python.exe manage.py check
C:\Projects\TaskFlow\.venv\Scripts\python.exe manage.py test
Start-Process -FilePath "C:\Projects\TaskFlow\.venv\Scripts\python.exe" -ArgumentList "manage.py","runserver","127.0.0.1:8000" -WindowStyle Hidden -WorkingDirectory "C:\Projects\TaskFlow"
```

**Attendu :**
- `System check identified no issues (0 silenced)`
- `Ran 79 tests ... OK`
- Parcours rapide : toutes les pages en **200**, **0 bouton/lien mort**,
  kanban, exports et assistant toujours fonctionnels

---

# ANNEXES

## Commandes de secours

```powershell
# Redemarrage complet
Stop-Process -Name python -Force
Start-Process -FilePath "C:\Projects\TaskFlow\.venv\Scripts\python.exe" -ArgumentList "manage.py","runserver","127.0.0.1:8000" -WindowStyle Hidden -WorkingDirectory "C:\Projects\TaskFlow"

# Reinitialiser les donnees demo (garde le schema)
C:\Projects\TaskFlow\.venv\Scripts\python.exe manage.py seed_demo --wipe

# Compter les donnees reelles (pour confronter les KPIs)
C:\Projects\TaskFlow\.venv\Scripts\python.exe manage.py shell -c "from projects.models import Project; from tasks.models import Task; print('projets:', Project.objects.count(), 'taches:', Task.objects.count())"

# Logs du serveur
Get-Content C:\Projects\TaskFlow\server_err.log -Tail 50
```

## URLs utiles

| URL | Rôle |
| --- | --- |
| `/` | Landing (anonyme) / dashboard (connecté) |
| `/accounts/login/`, `/register/`, `/profile/` | Authentification |
| `/projects/`, `/teams/` | Projets, équipes |
| `/tasks/`, `/tasks/board/`, `/tasks/<id>/` | Liste, Kanban, détail |
| `/agenda/`, `/agenda/events/` | Calendrier + JSON |
| `/reports/`, `/reports/export/excel/`, `/reports/export/pdf/` | Rapports, exports |
| `/notifications/`, `/search/?q=` | Notifications, recherche |
| `/assistant/`, `/assistant/send/` | Assistant IA |

## Anomalies connues (à ne pas confondre avec un bug en démo)

1. **`task_create`** : vue protégée uniquement par `@login_required` —
   toute personne connectée peut créer une tâche dans n'importe quel projet
   *(correctif proposé, non appliqué)*.
2. **`project_create`** : même schéma — ouvert à tous les rôles connectés ;
   le créateur devient automatiquement chef de projet.
3. Modèle IA : si NVIDIA retire un modèle du catalogue → **HTTP 410** avec
   message explicite (choisir un modèle actif via `GET /v1/models`).
