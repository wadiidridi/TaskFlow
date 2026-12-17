# TaskFlow — Scénario COMPLET et EXACT de démonstration (version détaillée)

> Date de référence : **14/12/2026** · Base : `taskflow_db_v3` (vierge créée « from 0 » le 14/12/2026)
> Chaque étape indique : **📍 Où** (URL/titre de page) · **👆 Clic exact**
> (libellé du bouton) · **✍️ Valeurs à saisir** · **✅ Ce qui s'affiche**.

---

## 🧭 GLOSSAIRE DE NAVIGATION (à connaître avant de commencer)

### Barre latérale GAUCHE (menu)
`Tableau de bord` · `Kanban` · `Tâches` · `Projets` · `Équipes` ·
`Calendrier` · `Rapports` · `Assistant IA` · *(`Administration` — visible
**uniquement** pour l'admin)* · en bas : lien avec le **nom complet** (profil)

### Barre HAUTE (navbar)
1. Logo **TaskFlow** → tableau de bord
2. Champ de recherche : `Rechercher projets, tâches, utilisateurs...`
3. 🔔 **Cloche** → page Notifications (pastille rouge = nombre de non-lues)
4. **Avatar rond** (initiales du nom, ex. `MD` pour Marie Dupont) → menu
   déroulant : `Profil` · `Modifier le profil` · **`Déconnexion`**

### Procédure de DÉCONNEXION (utilisée entre chaque compte)
**Cliquer l'avatar rond en haut à droite → « Déconnexion »** → retour à la
landing publique.

### Pages d'authentification
| Page | URL | Titre onglet | Boutons |
| --- | --- | --- | --- |
| Connexion | `/accounts/login/` | `Connexion - TaskFlow` | champ **Email**, champ **Mot de passe**, case `Se souvenir de moi`, lien `Accès démo : admin@taskflow.local`, bouton **Se connecter**, lien `Créer un compte` |
| Inscription | `/accounts/register/` | `Créer un compte - TaskFlow` | champs **Prénom**, **Nom**, **Email**, **Nom d'utilisateur**, **Votre rôle** *(Administrator / Project Manager / Team Member)*, **Mot de passe**, **Confirmer le mot de passe**, **Photo de profil (optionnel)**, bouton **Créer le compte**, lien `Se connecter` |

### Cartes de statistiques du tableau de bord (libellés exacts)
| # | Icône | Grand chiffre = | Libellé | Sous-texte |
| --- | --- | --- | --- | --- |
| 1 | 📁 bleu | total des projets | **Projets actifs** | `✓ X terminés` |
| 2 | ✓ vert | tâches DONE | **Tâches terminées** | `sur X au total` |
| 3 | ⏰ violet | tâches IN_PROGRESS | **En cours** | `X à faire · X en révision` |
| 4 | ⚠ rouge | tâches en retard | **En retard** | `À traiter en priorité` (rouge) ou `Tout est à jour` |

Puis : panneaux `Projets récents`, graphique `Tâches par statut` (Chart.js),
panneaux `Projets` et `Équipes`.

---

# ÉTAPE 0 — BASE VIERGE « FROM 0 » + DÉMARRAGE

## 0.1 — Créer et initialiser la base vierge (déjà fait le 14/12/2026)

📍 PowerShell — dans l'ordre :

```powershell
# 1. Créer la base (postgres, port 5433)
& "C:\Program Files\PostgreSQL\17\bin\psql.exe" -h 127.0.0.1 -p 5433 -U taskflow_user -d postgres -c "CREATE DATABASE taskflow_db_v3;"

# 2. Pointer le .env dessus (ligne DB_NAME=taskflow_db_v3)

# 3. Migrations + données de démonstration
C:\Projects\TaskFlow\.venv\Scripts\python.exe manage.py migrate
C:\Projects\TaskFlow\.venv\Scripts\python.exe manage.py seed_demo
```

✅ **Attendu :**
- `CREATE DATABASE` sans erreur — **jamais de SQLite** (vérifier `DB_NAME` dans `.env`)
- `migrate` : toutes les lignes `Applying ... OK` → **22 tables**
- `seed_demo` : `users: 10 · teams: 3 · projects: 5 · tasks: 30`
  (+ commentaires, notifications, événements) — **idempotent** (relancer ne
  crée aucun doublon)
- le seed donne à l'admin le mot de passe **`AdminTaskFlow2026!`**
  (et `is_staff`/`is_superuser` activés) ; tous les autres comptes :
  **`TaskFlow2026!`**

> ℹ️ Les anciennes bases `taskflow_db` et `taskflow_db_v2` restent intactes.
> Retour arrière : changer `DB_NAME` dans `.env` + redémarrer.

## 0.2 — Démarrage (PowerShell)

```powershell
Stop-Process -Name python -Force
C:\Projects\TaskFlow\.venv\Scripts\python.exe manage.py check
Start-Process -FilePath "C:\Projects\TaskFlow\.venv\Scripts\python.exe" -ArgumentList "manage.py","runserver","127.0.0.1:8000","--noreload" -WindowStyle Hidden -WorkingDirectory "C:\Projects\TaskFlow"
```

✅ `System check identified no issues (0 silenced)` puis le site répond sur
`http://127.0.0.1:8000/`

> ⚠️ **`--noreload`** : une seule instance sert le site (évite les doubles
> serveurs qui se volent le port 8000). Après une modification de code,
> relancer manuellement : `Stop-Process -Name python -Force` puis la commande
> ci-dessus.

**Vérification que le serveur tourne sur la bonne base :**

```powershell
C:\Projects\TaskFlow\.venv\Scripts\python.exe manage.py shell -c "from django.db import connection; from django.contrib.auth import get_user_model; from projects.models import Project; from tasks.models import Task; print('base:', connection.settings_dict['NAME'], '| users:', get_user_model().objects.count(), '| projects:', Project.objects.count(), '| tasks:', Task.objects.count())"
```

✅ `base: taskflow_db_v3 | users: 10 | projects: 5 | tasks: 30`

---

# ÉTAPE 1 — SIGN UP (nouveau compte)

📍 `/accounts/register/` — onglet **`Créer un compte - TaskFlow`**
✍️ Saisir **dans l'ordre affiché** :

| Libellé du champ | Valeur exacte |
| --- | --- |
| **Prénom** | `Jean` |
| **Nom** | `Demo` |
| **Email** | `soutenance.demo@taskflow.local` |
| **Nom d'utilisateur** | `soutenance.demo` |
| **Votre rôle** | `Team Member` ← 3e choix du menu déroulant |
| **Mot de passe** | `TaskFlow2026!` *(l'œil à droite le rend visible)* |
| **Confirmer le mot de passe** | `TaskFlow2026!` |
| **Photo de profil (optionnel)** | *(ne rien choisir)* |

👆 Bouton **`Créer le compte`**

✅ Attendu :
- le titre de la page change vers **Tableau de bord** (session « Jean Demo »)
- 4 cartes : **Projets actifs 0** (`0 terminés`) · **Tâches terminées 0**
  (`sur 0 au total`) · **En cours 0** (`0 à faire · 0 en révision`) ·
  **En retard 0** (`Tout est à jour`)
- le menu latéral **ne contient PAS** `Administration`
- 👉 **Déconnexion** (avatar → `Déconnexion`)

---

# ÉTAPE 2 — LOGIN ADMIN

📍 `/accounts/login/` — onglet **`Connexion - TaskFlow`**
✍️ | Libellé | Valeur |
|---|---|
| **Email** | `admin@taskflow.local` |
| **Mot de passe** | `AdminTaskFlow2026!` |

👆 Bouton **`Se connecter`**

✅ Attendu — **Tableau de bord admin, chiffres EXACTS** :

| Carte | Grand chiffre | Sous-texte |
| --- | --- | --- |
| **Projets actifs** | **5** | `0 terminés` |
| **Tâches terminées** | **10** | `sur 30 au total` |
| **En cours** | **5** | `10 à faire · 5 en révision` |
| **En retard** | **5** | `À traiter en priorité` |

+ menu latéral avec **`Administration`** en bas, panneau `Projets récents`,
graphique `Tâches par statut`.

*Vérification de vérité :*
```powershell
C:\Projects\TaskFlow\.venv\Scripts\python.exe manage.py shell -c "from django.contrib.auth import get_user_model; from projects.models import Project; from tasks.models import Task; from teams.models import Team; print('users:', get_user_model().objects.count(), '| teams:', Team.objects.count(), '| projects:', Project.objects.count(), '| tasks:', Task.objects.count())"
```
→ `users: 11 | teams: 3 | projects: 5 | tasks: 30`

---

# ÉTAPE 3 — PÉRIMÈTRES (séquence exacte des 3 comptes)

### 3.1 — Compte PM
👆 Avatar → **`Déconnexion`** → `/accounts/login/`
✍️ `pm.marie@taskflow.local` / `TaskFlow2026!` → **`Se connecter`**
📍 menu latéral → **`Projets`** → URL `/projects/`
✅ Liste **exactement 2 cartes** : `Migration vers le cloud` ·
`Refonte du site web` — **aucun autre projet**

### 3.2 — Compte MEMBER
👆 **`Déconnexion`** → login `lucas.martin@taskflow.local` / `TaskFlow2026!`
📍 **`Projets`**
✅ Liste de **5 projets** : `Refonte du site web` · `Application mobile
TaskFlow` · `Migration vers le cloud` · `Charte graphique 2026` ·
`Dashboard analytique`

### 3.3 — Refus d'accès admin (en lucas)
✍️ Dans la **barre d'adresse** taper : `http://127.0.0.1:8000/admin/`
✅ **Accès refusé** → page de connexion de l'administration (jamais
l'interface admin)

### 3.4 — Retour au compte principal
👆 **`Déconnexion`** → login **`pm.marie@taskflow.local`** / `TaskFlow2026!`
✅ **Rester connecté en Marie Dupont pour les étapes 4 → 14.**

*Chiffres du dashboard MARIE (état initial) :* **Projets actifs 2** ·
**Tâches terminées 4** (`sur 12 au total`) · **En cours 2** (`4 à faire ·
2 en révision`) · **En retard 2**

---

# ÉTAPE 4 — CRÉATION DE PROJET (en Marie)

📍 menu `Projets` → `/projects/` → 👆 bouton **`Nouveau projet`**
(page `Projet - TaskFlow` / formulaire, bouton de soumission libellé
**`Créer un projet`**, annulation = **`Annuler`**)

✍️ Saisir (libellés du formulaire en anglais) :

| Libellé affiché | Valeur exacte |
| --- | --- |
| **Name** * | `Projet Soutenance 2026` |
| **Priority** | `High` |
| **Description** | `Projet de démonstration pour la soutenance universitaire TaskFlow.` |
| **Start date** | `2026-12-01` |
| **Deadline** | `2026-12-12` ⚠️ date **passée** = projet en retard |
| **Status** | `Active` |
| **Project manager** | `Marie Dupont` *(champ remplacé de toute façon par le créateur)* |
| **Team** | `Équipe Produit` |

👆 Bouton **`Créer un projet`**

✅ Attendu :
- bandeau vert : **`Le projet 'Projet Soutenance 2026' a été créé.`**
- page détail du projet avec badges : `Active` (vert) · `High` (jaune) ·
  **`En retard`** (rouge, remplace l'échéance) · `Progression: 0%`
- boutons : `Retour` · `Modifier` · **`+ Membre`** · `Supprimer`
- cartes : **`Membres (1)`** avec `Marie Dupont (pm.marie@taskflow.local)`
  badge `Manager` · **`Tâches (0)`** → `Aucune tâche` *(à vérifier : le
  texte exact est `Aucune tâche` ou `Aucune tâche pour l'instant`)*
- menu `Projets` → **3 projets** pour Marie

---

# ÉTAPE 5 — AJOUT D'UN MEMBRE

📍 Dans le détail `Projet Soutenance 2026` → 👆 bouton **`+ Membre`**
(page `Ajouter un membre à Projet Soutenance 2026`)

✍️ | Libellé | Valeur |
|---|---|
| **User** | `Lucas Martin (lucas.martin@taskflow.local)` |
| **Role** | `Membre` |

👆 Bouton **`Ajouter`**

✅ Attendu : retour sur le détail, carte **`Membres (2)`** avec
`Marie Dupont` (badge `Manager`) et `Lucas Martin` (badge `Membre`)

---

# ÉTAPE 6 — CRÉATION DE 3 TÂCHES (en Marie)

📍 menu `Tâches` → `/tasks/` → 👆 bouton **`Nouvelle tâche`**
(formulaire, libellés anglais, bouton de soumission **`Nouvelle tâche`**,
annulation **`Annuler`**)

### Tâche A — EN RETARD
| Libellé affiché | Valeur exacte |
| --- | --- |
| **Title** * | `Tester l'application avant la soutenance` |
| **Project** * | `Projet Soutenance 2026` |
| **Assigned to** | `Julie Roux` |
| **Description** | `Vérifier tous les modules et corriger les anomalies bloquantes.` |
| **Start date** | `2026-12-01` |
| **Due date** | `2026-12-10` ⚠️ passée |
| **Status** | `To Do` |
| **Priority** | `Critical` |
| **Estimated hours** | `6` |
| **Actual hours** | `0` |

### Tâche B — URGENTE
| **Title** * | `Rédiger le rapport de soutenance` |
| --- | --- |
| **Project** * | `Projet Soutenance 2026` |
| **Assigned to** | `Marie Dupont` |
| **Description** | `Finaliser le rapport PDF et le déposer sur l'espace universitaire.` |
| **Start date** | `2026-12-14` |
| **Due date** | `2026-12-16` |
| **Status** | `In Progress` |
| **Priority** | `High` |
| **Estimated hours** | `8` |
| **Actual hours** | `2` |

### Tâche C — CETTE SEMAINE
| **Title** * | `Préparer les diapositives` |
| --- | --- |
| **Project** * | `Projet Soutenance 2026` |
| **Assigned to** | `Lucas Martin` |
| **Description** | `Slides de démonstration : architecture, sécurité, assistant IA.` |
| **Start date** | `2026-12-14` |
| **Due date** | `2026-12-18` |
| **Status** | `To Do` |
| **Priority** | `Medium` |
| **Estimated hours** | `4` |
| **Actual hours** | `0` |

👆 **`Nouvelle tâche`** pour chacune (retour à la liste après chaque création)

✅ Attendu après les 3 créations :
- liste `/tasks/` : **33 tâches** (barre de filtres : To Do 12 ·
  In Progress 6 · In Review 5 · Done 10)
- détail `Projet Soutenance 2026` : carte **`Tâches (3)`**, progression
  toujours **0%**
- **Dashboard Marie** (menu `Tableau de bord`) :

| Carte | Avant | **Après** |
| --- | --- | --- |
| Projets actifs | 2 | **3** |
| Tâches terminées | 4 sur 12 | **4 sur 15** |
| En cours | 2 *(4 à faire · 2 en révision)* | **3** *(6 à faire · 2 en révision)* |
| En retard | 2 | **3** |

- **charge par membre** (pour l'étape 14) : **Marie Dupont 7** ·
  Thomas Bernard 6 · Lucas Martin 6 · Julie Roux 6 · Sofia Rossi 5 ·
  Amina Diallo 3

---

# ÉTAPE 7 — KANBAN

📍 menu **`Kanban`** → `/tasks/board/` (4 colonnes : `To Do` ·
`In Progress` · `In Review` · `Done` avec compteurs)

👆 **Glisser** la carte `Préparer les diapositives` de la colonne
**To Do** vers **In Progress** → puis **F5**

✅ Attendu : colonnes **To Do 11** et **In Progress 7**, et les compteurs
**restent** après F5 (persisté en base).
*Dashboard Marie après le déplacement : carte **En cours 4** (`5 à faire ·
2 en révision`)*

---

# ÉTAPE 8 — COMMENTAIRE + NOTIFICATION (2 fenêtres)

### Fenêtre 1 — Marie commente
📍 `/tasks/` → cliquer le titre **`Préparer les diapositives`**
✍️ Zone `Écrire un commentaire...` → taper exactement :
`Pense à inclure la démonstration de l'assistant IA.`
👆 Bouton **`Publier`**

✅ Attendu : bloc `Commentaires (1)` avec avatar initiales `MD`,
`Marie Dupont`, horodatage, le texte publié.

### Fenêtre 2 — Lucas reçoit la notification
👆 **`Déconnexion`** → login `lucas.martin@taskflow.local` / `TaskFlow2026!`
✅ **Cloche 🔔 avec pastille rouge `1`** en barre haute
📍 cliquer la cloche → `/notifications/` :
- bandeau : badge rouge **`1 non lue`**
- ligne : titre en gras + badge **`Nouveau`**, message, `il y a X minutes`,
  tag `Commentaire`, lien **`Voir la tâche →`**
👆 bouton **✓** (title `Marquer comme lu`) puis bouton
**`Tout marquer comme lu`**
✅ badge → **`Tout est à jour`**, bouton `Tout marquer comme lu` grisé,
cloche sans pastille

---

# ÉTAPE 9 — PIÈCES JOINTES (retour en Marie)

👆 `Déconnexion` → login `pm.marie@taskflow.local` / `TaskFlow2026!`
📍 `/tasks/` → `Tester l'application avant la soutenance` → panneau droit
**`Pièces jointes`**

1. 👆 champ fichier → choisir `C:\Projects\TaskFlow\README.md` →
   bouton **`Ajouter`**
   ✅ ligne `README.md` avec icône + bouton **⬇ téléchargement** (le rouvrir
   prouve le bon stockage)
2. Gros fichier (rejet attendu) :
   ```powershell
   New-Item -ItemType Directory -Force -Path C:\Temp | Out-Null
   [IO.File]::WriteAllBytes("C:\Temp\gros_fichier.txt", (New-Object byte[] (11MB)))
   ```
   → choisir `C:\Temp\gros_fichier.txt` → **`Ajouter`**
   ✅ message d'erreur explicite (limite **`10 Mo maximum`** affichée sous
   le champ)

---

# ÉTAPE 10 — AGENDA (en Marie)

📍 menu **`Calendrier`** → `/agenda/` (FullCalendar en français, légende
des couleurs)

👆 Cliquer sur le **16 décembre 2026** → modal de création
✍️ | Champ | Valeur |
|---|---|
| Titre | `Répétition générale soutenance` |
| Date | `2026-12-16` |

👆 Bouton **`Ajouter`** → puis **F5**

✅ Attendu : pastille de l'événement toujours affichée le 16/12 après
rafraîchissement ; en ouvrant `/agenda/events/` : flux **JSON** contenant
`Répétition générale soutenance` + les échéances de tâches colorées par
priorité + deadlines de projets.

---

# ÉTAPE 11 — RECHERCHE (en Marie)

📍 **Champ de recherche de la barre haute** (`Rechercher projets, tâches,
utilisateurs...`) :

| Recherche | Résultat attendu |
| --- | --- |
| `cloud` → Entrée | sections `Projets (1)` avec `Migration vers le cloud` |
| `Dashboard analytique` → Entrée | **`Projets (0)`** — aucune fuite hors périmètre |

---

# ÉTAPE 12 — RAPPORTS & EXPORTS

📍 menu **`Rapports`** → `/reports/`
✅ cartes `Projets suivis` … `Tâches en retard`, graphiques
`Tâches par statut` et `Projets par statut`, boutons d'export.

👆 **Export Excel** → ouvrir le fichier → en-tête binaire **`PK`** (3
feuilles : Projets, Tâches, Résumé)
👆 **Export PDF** → ouvrir → en-tête **`%PDF`**, contenu = données de
l'utilisateur connecté
📍 sous-pages `Rapports → Projets` (`/reports/projets/`, colonne `Tâches`)
et `Rapports → Tâches` (`/reports/taches/`, 4 cartes de stats)

---

# ÉTAPE 13 — ASSISTANT IA ⭐ (en Marie)

📍 menu **`Assistant IA`** → `/assistant/`
✅ en-tête `TaskFlow AI Assistant`, badge **`En ligne`** (vert), **aucun
bandeau jaune**, panneau `Historique` à gauche, état vide avec les **5
chips** : `Quels projets sont en retard ?` · `Quelles sont mes tâches
urgentes ?` · `Résume mes projets.` · `Qui a le plus de tâches assignées ?`
· `Montre mes prochaines échéances.`, champ + bouton **`Envoyer`**

### Questions à poser (valeurs exactes) et réponses attendues

| # | Question (cliquer la chip ou taper) | Réponse attendue |
| --- | --- | --- |
| 1 | `Quels projets sont en retard ?` | **1 seul projet : `Projet Soutenance 2026`** (échéance 12/12/2026, 2 jours de retard). Les 2 autres projets de Marie ont des échéances 2027 → **jamais cités** |
| 2 | `Quelles sont mes tâches urgentes ?` | `Tester l'application avant la soutenance` (en retard) · `Rédiger le rapport de soutenance` (16/12, High) · + ses 2 retards existants `Intégration de la page d'accueil` et `Bascule de la base de données` — **jamais** les tâches hors de ses projets |
| 3 | `Qui a le plus de tâches assignées ?` | **Marie Dupont : 7** (Thomas Bernard 6, Lucas Martin 6, Julie Roux 6, Sofia Rossi 5, Amina Diallo 3) — chiffres **identiques** au dashboard (calcul Django) |
| 4 | `Montre mes prochaines échéances.` | `Rédiger le rapport de soutenance` — 16/12 (dans 2 j) · `Préparer les diapositives` — 18/12 (dans 4 j) |
| 5 | `Résume mes projets.` | **3 projets** : `Refonte du site web` (Active, 28/01/2027, 33 %) · `Migration vers le cloud` (Planning, 13/04/2027, 33 %) · `Projet Soutenance 2026` (Active, **en retard**, 0 %) |

**Comportement observable à chaque envoi :** bulle bleue **à droite** →
pastilles de chargement **à gauche** → réponse, scroll automatique,
bouton `Envoyer` désactivé pendant l'attente.

### Historique
1. 👆 **`Nouvelle conversation`** (en haut à droite) → poser 2 questions
   consécutives → l'historique de gauche se remplit, **titre = 1re question**
2. **F5** → les bulles **persistent** (base PostgreSQL)
3. Survol d'une entrée d'historique → **poubelle** → confirmation →
   supprimée

### Preuve de vérité (option, redoutable devant le jury)
```powershell
C:\Projects\TaskFlow\.venv\Scripts\python.exe manage.py shell -c "from accounts.models import User; from reports.utils import get_scope; from django.utils import timezone; m=User.objects.get(email='pm.marie@taskflow.local'); pj,tk=get_scope(m); print('projets:',[p.name for p in pj]); print('retards:', list(tk.filter(due_date__lt=timezone.now().date()).exclude(status='DONE').values_list('title',flat=True)))"
```
→ `projets: [... 'Projet Soutenance 2026']` · `retards: [..., 'Tester
l'application avant la soutenance', ...]` — **l'IA n'a rien inventé**.

---

# ÉTAPE 14 — SÉCURITÉ (tests rapides)

| # | Action | Attendu |
| --- | --- | --- |
| 14.1 | Fenêtre **privée** → `http://127.0.0.1:8000/tasks/` | redirection vers `Connexion - TaskFlow` |
| 14.2 | Lucas, envoi d'un `conversation_id` de Marie sur `/assistant/send/` (PowerShell/curl) | **HTTP 404** |
| 14.3 | `Ctrl+U` sur `/assistant/` → `Ctrl+F` → taper `nvapi` | **0 résultat** (clé jamais dans le HTML) |
| 14.4 | *(Optionnel)* vider `NVIDIA_API_KEY=` dans `.env` + redémarrer | bandeau `Assistant IA non configuré` listant `NVIDIA_API_KEY` + envoi en **503** avec message français explicite, **0 conversation créée** |

---

# ÉTAPE 15 — RÉGRESSION FINALE

```powershell
Stop-Process -Name python -Force
C:\Projects\TaskFlow\.venv\Scripts\python.exe manage.py check
C:\Projects\TaskFlow\.venv\Scripts\python.exe manage.py test
Start-Process -FilePath "C:\Projects\TaskFlow\.venv\Scripts\python.exe" -ArgumentList "manage.py","runserver","127.0.0.1:8000","--noreload" -WindowStyle Hidden -WorkingDirectory "C:\Projects\TaskFlow"
```
✅ `0 issue` + `Ran 79 tests ... OK` + parcours rapide : toutes pages 200,
0 bouton mort.

---

# 📋 TABLEAU DE BORD DES CHIFFRES (avant/après)

| Moment | Projets actifs | Tâches terminées | En cours | En retard |
| --- | --- | --- | --- | --- |
| **Admin, état initial** | 5 *(0 terminés)* | 10 sur 30 | 5 *(10 à faire · 5 en révision)* | 5 |
| **Marie, état initial** | 2 | 4 sur 12 | 2 *(4 à faire · 2 en révision)* | 2 |
| **Marie, après étapes 4-6** | **3** | **4 sur 15** | **3** *(6 à faire · 2 en révision)* | **3** |
| **Marie, après étape 7 (drag)** | 3 | 4 sur 15 | **4** *(5 à faire · 2 en révision)* | 3 |
| **Admin, si revu après étape 6** | 6 | 10 sur 33 | 6 *(12 à faire · 5 en révision)* | 6 |

# 📋 IDENTIFIANTS ET VALEURS — CARTE MÉMOIRE

| Usage | Identifiant | Mot de passe |
| --- | --- | --- |
| Admin | `admin@taskflow.local` | `AdminTaskFlow2026!` |
| PM (personnage principal) | `pm.marie@taskflow.local` | `TaskFlow2026!` |
| Membre (2e fenêtre) | `lucas.martin@taskflow.local` | `TaskFlow2026!` |
| Compte créé à l'étape 1 | `soutenance.demo@taskflow.local` | `TaskFlow2026!` |

| Élément | Valeur exacte |
| --- | --- |
| Projet | `Projet Soutenance 2026` — start `2026-12-01`, deadline **`2026-12-12`**, High, Active, équipe `Équipe Produit` |
| Tâche A (retard) | `Tester l'application avant la soutenance` — Julie Roux, **due `2026-12-10`**, Critical, To Do |
| Tâche B (urgent) | `Rédiger le rapport de soutenance` — Marie Dupont, **due `2026-12-16`**, High, In Progress |
| Tâche C (semaine) | `Préparer les diapositives` — Lucas Martin, **due `2026-12-18`**, Medium, To Do |
| Membre ajouté | `Lucas Martin` → rôle `Membre` |
| Commentaire | `Pense à inclure la démonstration de l'assistant IA.` (bouton `Publier`) |
| Événement | `Répétition générale soutenance` — 16/12/2026 (bouton `Ajouter`) |
| Recherche positive / négative | `cloud` (1 résultat) / `Dashboard analytique` (0 résultat) |

> ⚠️ Dates au format **AAAA-MM-JP** dans les champs `type="date"` ·
> les libellés des formulaires projet/tâche sont en **anglais**
> (Name, Due date…) · les valeurs de listes déroulantes aussi
> (Active, High, To Do…)
