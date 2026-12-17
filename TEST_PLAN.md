# TaskFlow — Plan de tests « mode pro » (soutenance)

Séquence complète de vérification, de la préparation à la régression finale.
Durée estimée : **35-45 min**. Chaque phase indique **l'action**, **le compte**
et **le résultat attendu**.

**Comptes :**

| Rôle | Email | Mot de passe |
| --- | --- | --- |
| Admin | `admin@taskflow.local` | `AdminTaskFlow2026!` |
| Chef de projet | `pm.marie@taskflow.local` | `TaskFlow2026!` |
| Membre | `lucas.martin@taskflow.local` | `TaskFlow2026!` |

---

## Phase 0 — Préparation propre (5 min)

```powershell
# 1. Arreter tout
Stop-Process -Name python -Force

# 2. Controles statiques
cd C:\Projects\TaskFlow
C:\Projects\TaskFlow\.venv\Scripts\python.exe manage.py check
C:\Projects\TaskFlow\.venv\Scripts\python.exe manage.py test

# 3. Donnees fraiches (idempotent)
C:\Projects\TaskFlow\.venv\Scripts\python.exe manage.py seed_demo

# 4. Demarrage
Start-Process -FilePath "C:\Projects\TaskFlow\.venv\Scripts\python.exe" -ArgumentList "manage.py","runserver","127.0.0.1:8000" -WindowStyle Hidden -WorkingDirectory "C:\Projects\TaskFlow"
```

**Attendu :**
- `System check identified no issues (0 silenced)`
- `Ran 79 tests ... OK`
- `seed_demo` : « déjà en place » (idempotent, 0 doublon)
- `http://127.0.0.1:8000/` répond **200** (landing publique si anonyme)

---

## Phase 1 — Authentification & rôles (5 min)

| # | Action | Compte | Attendu |
| --- | --- | --- | --- |
| 1.1 | Ouvrir `/` anonyme | — | Landing publique, boutons connexion/inscription |
| 1.2 | S'inscrire (nouveau email) | — | Redirection **302 → dashboard**, session créée |
| 1.3 | Se déconnecter puis `/accounts/login/` | admin | Connexion OK, **œil** affiche le mot de passe |
| 1.4 | Dashboard | admin | Statistiques **réelles** + graphiques Chart.js |
| 1.5 | Re-login | pm.marie | Voit **ses** projets uniquement (pas ceux des autres PM) |
| 1.6 | Re-login | lucas.martin | Voit ses tâches + projets dont il est membre |
| 1.7 | Taper `/admin/` en étant lucas | lucas | **Accès refusé** (redirect/403) |
| 1.8 | Profil → changer mot de passe | admin | Formulaire OK, reconnexion avec le nouveau |

---

## Phase 2 — Projets & équipes (5 min)

| # | Action | Attendu |
| --- | --- | --- |
| 2.1 | `/projects/` → **Nouveau projet** (marie) | Formulaire (nom, statut, priorité, échéance) |
| 2.2 | Créer « Projet Démo Soutenance » | Message succès, **marie devient `project_manager`** + membership MANAGER |
| 2.3 | Détail projet → ajouter membre (lucas, rôle MEMBER) | Membre ajouté, visible dans la liste |
| 2.4 | Éditer le projet (changer statut → ACTIVE) | Modification enregistrée |
| 2.5 | Créer 2 tâches dont 1 DONE | **Progression recalculée (ex. 50 %)** |
| 2.6 | `/teams/` → créer une équipe + leader + membres | CRUD complet, leader visible |

---

## Phase 3 — Tâches & Kanban (5 min)

| # | Action | Attendu |
| --- | --- | --- |
| 3.1 | `/tasks/` → Nouvelle tâche (assignée à lucas, échéance proche) | Création OK |
| 3.2 | `/tasks/board/` | 4 colonnes, compteurs réels |
| 3.3 | **Glisser une carte** d'une colonne à l'autre | Carte déplacée, **compteur mis à jour**, persistance au refresh (endpoint AJAX) |
| 3.4 | Détail tâche → ajouter un commentaire | Commentaire affiché + **notification à l'assigné** |
| 3.5 | Détail tâche → joindre un fichier (≤ 10 Mo) | Upload OK, **téléchargement** fonctionne |
| 3.6 | Tester un fichier > 10 Mo | Rejet avec message explicite |

---

## Phase 4 — Notifications (3 min)

| # | Action | Compte | Attendu |
| --- | --- | --- | --- |
| 4.1 | Voir la **cloche** | lucas | **Compteur +1** (commentaire/assignation reçus) |
| 4.2 | Ouvrir `/notifications/` | lucas | Liste réelle avec lien vers la tâche |
| 4.3 | « Marquer comme lu » puis « tout marquer lu » | lucas | Compteur → 0 |

---

## Phase 5 — Agenda (3 min)

| # | Action | Attendu |
| --- | --- | --- |
| 5.1 | `/agenda/` | FullCalendar **en français**, légende couleurs |
| 5.2 | Échéances de tâches = pastilles colorées par priorité | Couleurs conformes à la légende |
| 5.3 | Cliquer un jour → modal création d'événement | Événement créé, **persiste au refresh** |
| 5.4 | `/agenda/events/` | Flux **JSON** valide (échéances + projets + événements) |

---

## Phase 6 — Dashboard, recherche, rapports & exports (6 min)

| # | Action | Attendu |
| --- | --- | --- |
| 6.1 | `/` (dashboard) | KPIs = **nombres exacts** de la base (compter à la main sur un écran) |
| 6.2 | Graphiques | Chart.js affichés (aucun bloc vide) |
| 6.3 | `/search/?q=mot` | Résultats **filtrés par permissions** (aucune fuite inter-projets) |
| 6.4 | `/reports/` | KPIs + 2 graphiques |
| 6.5 | `/reports/projets/` et `/reports/taches/` | 2 rapports détaillés |
| 6.6 | **Export Excel** | Fichier `.xlsx` ouvre, entête binaire **`PK`** |
| 6.7 | **Export PDF** | Fichier ouvre, entête **`%PDF`**, données de l'utilisateur |

---

## Phase 7 — Assistant IA (6 min)

Prérequis : `NVIDIA_API_KEY` dans `.env` + serveur redémarré.

| # | Action | Attendu |
| --- | --- | --- |
| 7.1 | `/assistant/` | Bandeau « non configuré » **absent**, badge **En ligne**, 5 questions suggérées |
| 7.2 | Cliquer « Quels projets sont en retard ? » | Bulle user (droite) → **loading** → réponse IA (gauche), scroll auto |
| 7.3 | Vérifier la réponse **contre la base** | L'IA ne cite que des **projets/tâches réels** et **visibles par le compte utilisé** (test croisé : 5 tâches en retard en base, seulement 2 pour marie → elle ne doit citer que ces 2-là) |
| 7.4 | Poser « Qui a le plus de tâches assignées ? » | Chiffres **cohérents** avec le dashboard (calcul Django, pas l'IA) |
| 7.5 | Nouvelle conversation → poser 2 questions | Historique se remplit, titre = 1re question |
| 7.6 | Ouvrir une conversation puis rafraîchir | Messages **persistés** en PostgreSQL |
| 7.7 | Supprimer une conversation (icône poubelle, confirmation) | Disparaît de l'historique |
| 7.8 | **Sécurité** : en `curl`/PowerShell, envoyer `conversation_id` d'un **autre utilisateur** | **404** (jamais 200) |
| 7.9 | Couper la clé (`NVIDIA_API_KEY=`) + redémarrer | Bandeau réapparaît + envoi → **503 JSON explicite**, **0 simulation** |

---

## Phase 8 — Régression finale (3 min)

```powershell
C:\Projects\TaskFlow\.venv\Scripts\python.exe manage.py check
C:\Projects\TaskFlow\.venv\Scripts\python.exe manage.py test
```

**Attendu :** `0 issue` + `Ran 79 tests ... OK`

Puis parcours rapide : aucune page en erreur (200), **0 bouton/lien mort**
(partout `href="#"` fonctionnels uniquement si gérés par JS), cloche, exports
et assistant toujours OK.

---

## Commandes de secours

```powershell
# Redemarrage complet (arret + demarrage)
Stop-Process -Name python -Force
Start-Process -FilePath "C:\Projects\TaskFlow\.venv\Scripts\python.exe" -ArgumentList "manage.py","runserver","127.0.0.1:8000" -WindowStyle Hidden -WorkingDirectory "C:\Projects\TaskFlow"

# Reinitialiser les donnees demo
C:\Projects\TaskFlow\.venv\Scripts\python.exe manage.py seed_demo --wipe

# Logs du serveur
Get-Content C:\Projects\TaskFlow\server_err.log -Tail 50

# Verifier que le serveur repond
Invoke-WebRequest -Uri "http://127.0.0.1:8000/accounts/login/" -UseBasicParsing -TimeoutSec 10 | Select-Object StatusCode
```

## Points de vigilance avant la soutenance

1. **`task_create`** : la vue n'a que `@login_required` (toute personne
   connectée peut créer une tâche dans n'importe quel projet) — correctif
   proposé, à appliquer avant la démo.
2. **`project_create`** : même schéma, ouvert à tous les rôles connectés
   (le créateur devient chef de projet).
3. **Clé IA** : ne jamais montrer `.env` à l'écran ; l'assistant sans clé
   affiche une erreur explicite (jamais de réponse simulée).
4. **PostgreSQL uniquement** : jamais SQLite (récupérer le nom de la base
   avec `DB_NAME` dans `.env` si on vous le demande).
