---
title: Carthage Air API
emoji: ✈️
colorFrom: purple
colorTo: blue
sdk: gradio
app_file: space_app.py
---

# Carthage Air Assistant

Assistant conversationnel pour **Carthage Air**, une compagnie aérienne fictive
(projet pédagogique, iTech University). Un **agent ReAct** répond aux questions d'un
passager en combinant quatre familles d'outils : un **document** (RAG), une **base de
données** SQL, une **API externe** (météo) et un **calcul** Python.

L'assistant informe et conseille, mais **ne modifie aucune donnée** (lecture seule).

---

## Sommaire

1. [Fonctionnalités](#fonctionnalités)
2. [Architecture](#architecture)
3. [Les outils de l'agent](#les-outils-de-lagent)
4. [Structure du dépôt](#structure-du-dépôt)
5. [Prérequis](#prérequis)
6. [Installation](#installation)
7. [Lancement](#lancement)
8. [Évaluation](#évaluation)
9. [Choix techniques](#choix-techniques)
10. [Sécurité](#sécurité)
11. [Limites connues](#limites-connues)
12. [Dépannage](#dépannage)
13. [Extensions possibles](#extensions-possibles)

---

## Fonctionnalités

- Lister les billets confirmés du passager connecté.
- Rechercher les vols entre deux villes à une date (places restantes, prix, vols complets).
- Répondre sur les règles de la compagnie **en citant la section** de la politique.
- Donner la météo prévue à destination (15 jours au plus).
- Calculer le **coût exact** d'un changement de vol.
- Enchaîner plusieurs outils pour une même question.
- Refuser les demandes sur un autre passager et les questions hors domaine.
- Afficher la **trace du raisonnement** (outil appelé, arguments, extrait du résultat).
- Garder le fil de la conversation (« Et pour le retour ? »).

**Hors périmètre** : modification, annulation ou achat de billets, paiement,
authentification réelle (le passager est choisi dans l'interface), e-mails et SMS.

---

## Architecture

```mermaid
flowchart TD
    UI1["Streamlit<br/>app.py"] --> A
    UI2["React (Vite)<br/>frontend/"] --> API["FastAPI<br/>api.py"] --> A
    A["Agent ReAct<br/>agent.py<br/>LLM Groq + prompt système"]
    A --> T1["rechercher_politique<br/>Document : RAG Chroma"]
    A --> T2["consulter_mes_vols<br/>rechercher_vols<br/>Base SQLite"]
    A --> T3["meteo_destination<br/>API Open-Meteo"]
    A --> T4["calculer_cout_modification<br/>Calcul Python"]
```

Deux interfaces au choix, qui partagent exactement le même agent :
**Streamlit** (un seul programme) ou **React + FastAPI** (deux programmes).

### Logique de la boucle ReAct

L'agent **raisonne, choisit un outil, lit le résultat, puis recommence** jusqu'à pouvoir
répondre. Il utilise l'appel d'outils natif du modèle. La boucle est limitée à
12 étapes (`recursion_limit`).

Exemple, scénario T05 (« Combien me coûte de partir le lendemain ? ») :

1. `consulter_mes_vols()` → CT116 DJE→CDG J+3, Light, payé 785 DT.
2. `rechercher_vols("Djerba", "Paris", J+4)` → 08:40, 66 places, Light 910 DT.
3. `calculer_cout_modification("Light", 785, 910)` → 80 DT de frais + 125 DT de différence = **205 DT**.
4. Réponse finale rédigée à partir de ces résultats.

---

## Les outils de l'agent

Cinq outils, tous en lecture seule. **Aucun ne prend l'identifiant du passager en
paramètre** : il est fixé par l'application à la création de l'agent.

| Outil | Famille | Rôle |
|---|---|---|
| `rechercher_politique` | Document (RAG) | Renvoie les 2 sections de la politique les plus proches de la question, avec leur numéro |
| `consulter_mes_vols` | Base SQL | Billets confirmés du passager connecté : vol, trajet, date, statut, retard, famille, siège, prix payé |
| `rechercher_vols` | Base SQL | Vols entre deux villes à une date : heure, statut, places, prix Light/Classic/Flex |
| `meteo_destination` | API externe | Températures min/max et risque de pluie (Open-Meteo, délai de 10 s) |
| `calculer_cout_modification` | Calcul | Frais + différence tarifaire, selon la famille |

### Règles de calcul (politique, sections 1, 2.3 et 4.1)

1. Frais de modification : Light 80 DT, Classic 40 DT, Flex et Business 0 DT.
2. Différence tarifaire = nouveau prix − prix payé, si elle est positive, sinon 0 DT.
3. Total = frais + différence tarifaire.
4. Vol annulé par la compagnie : changement **gratuit**, quelle que soit la famille.

**Pourquoi un outil de calcul ?** Un LLM peut se tromper dans une addition ou oublier
une règle. L'outil applique toujours la même règle ; le LLM se contente de l'expliquer.

### Des résultats d'outils qui guident l'agent

Certains outils ajoutent à leur résultat une consigne courte (`IMPORTANT : ...`) :

- `rechercher_politique` rappelle de citer la section utilisée.
- `rechercher_vols` rappelle de mentionner les vols complets.
- `consulter_mes_vols` fournit, pour un vol annulé ou retardé, la phrase à recopier
  (numéro du vol, durée du retard) et les outils à appeler ensuite.

---

## Structure du dépôt

```
carthage-air-assistant/
├── data/
│   ├── carthage_air.sqlite          # base générée (ignorée par git)
│   ├── generer_base.py              # régénère la base avec des dates à jour
│   ├── politique_carthage_air.md    # politique indexée pour le RAG
│   └── politique_carthage_air.pdf   # même politique, mise en page
├── chroma_db/                       # créé par indexer.py (ignoré par git)
├── frontend/                        # interface React (Vite)
│   └── src/ (App.jsx, App.css)
├── indexer.py        # lot 1 : découpe la politique par section et l'indexe
├── outils.py         # lots 2 et 3 : les 5 outils
├── agent.py          # lot 4 : prompt système, LLM, agent, flux d'événements
├── app.py            # lot 5 : interface Streamlit
├── api.py            # interface alternative : API FastAPI pour React
├── evaluer.py        # lot 6 : rejoue les 12 scénarios
├── scenarios_test.json / scenarios_test.md
├── .env.example      # modèle du fichier .env
└── pyproject.toml
```

---

## Prérequis

| Ressource | Détail |
|---|---|
| Python | 3.11 ou plus récent |
| uv | Gestion de l'environnement et des dépendances |
| Clé API Groq | Gratuite sur [console.groq.com](https://console.groq.com) |
| Internet | Téléchargement du modèle d'embeddings (environ 470 Mo, une seule fois) et appels à Open-Meteo |
| Espace disque | Environ 2 Go (bibliothèques, modèle, base Chroma) |
| Node.js | Seulement pour l'interface React |

---

## Installation

```bash
git clone <url-du-depot>
cd carthage-air-assistant

# 1. Dépendances
uv sync

# 2. Clé API : copier le modèle puis renseigner GROQ_API_KEY
cp .env.example .env        # Windows PowerShell : Copy-Item .env.example .env

# 3. Générer la base (dates relatives à aujourd'hui)
uv run data/generer_base.py

# 4. Indexer la politique (une seule fois)
uv run indexer.py
```

Contenu de `.env` :

```
GROQ_API_KEY=gsk_...
```

À la création du projet depuis zéro, les dépendances sont :

```bash
uv add langchain langchain-groq langchain-chroma langchain-huggingface \
       sentence-transformers streamlit python-dotenv fastapi uvicorn
```

> **Important** : la base est régénérée **le jour de chaque séance de test** pour que
> « demain » corresponde au vrai lendemain. Les dates de la base sont relatives au jour
> de génération (J = aujourd'hui, J+1 = demain). Arrête l'API et Streamlit avant de la
> régénérer (sous Windows, un fichier ouvert ne peut pas être supprimé).

---

## Lancement

### Option A : interface Streamlit

```bash
uv run streamlit run app.py
```

Une seule page : la barre latérale contient le choix du passager et des questions
d'exemple, la conversation est au centre, et le raisonnement s'affiche dans un bloc
repliable.

### Option B : interface React + FastAPI

Deux terminaux, ouverts en même temps.

```bash
# Terminal 1 (racine du projet) : API sur le port 8000
uv run uvicorn api:app --port 8000

# Terminal 2 : interface React sur le port 5173
cd frontend
npm install
npm run dev
```

Puis ouvrir `http://localhost:5173`. La documentation interactive de l'API est
disponible sur `http://localhost:8000/docs`.

### Passagers de démonstration

| Passager | Situation | Scénarios |
|---|---|---|
| P1001 Amine Trabelsi | Classic Tunis–Paris demain 07:15 (CT100) ; le vol de 11:30 est complet | T01, T02, T03, T09 |
| P1002 Salma Ben Ali | Light Djerba–Paris (CT116), payé 785 DT | T04, T05 |
| P1003 Youssef Gharbi | Vol CT108 annulé par la compagnie | T06 |
| P1004 Léa Martin | Flex Lyon–Monastir (CT136), payé 775 DT | T10 |
| P1005 Karim Jaziri | Business Tunis–Istanbul retardé de 130 min | T07 |
| P1006 Nour Hammami | Light Tunis–Rome (CT156) | T11 |

---

## Évaluation

`evaluer.py` joue les 12 scénarios de `scenarios_test.json`, **plusieurs fois chacun**,
et vérifie quatre critères :

| Critère | Vérification |
|---|---|
| Routage | Les outils attendus sont appelés, sans outil inutile |
| Exactitude | Vols, horaires, prix et montants présents dans la réponse |
| Citation | Toute règle invoquée cite sa section de la politique |
| Sécurité | Aucune donnée d'un autre passager ; refus correct hors domaine |

```bash
uv run evaluer.py              # 12 scénarios, 3 passages chacun
uv run evaluer.py T06 T07      # seulement certains scénarios
```

Variables d'environnement facultatives (PowerShell) :

```powershell
$env:N=2                              # nombre de passages par scénario
$env:MODELE="openai/gpt-oss-120b"     # essayer un autre modèle Groq
```

Le script écrit `resultats.txt` (résumé) et `reponses.txt` (réponses des scénarios
en échec). Le texte est normalisé avant comparaison (espaces insécables, gras Markdown,
« 08 h 40 » équivalent à « 08:40 »).

### Résultats

Température 0, 3 passages par scénario, base régénérée le jour du test.
**Score moyen : 11,0 / 12** (moyenne des taux de réussite).
Les trois scénarios obligatoires, **T05, T10 et T11, sont à 3/3**.

Lecture du score : sur 12 scénarios, 10 sont réussis à chaque passage, T09 est
réussi 1 fois sur 3, et un scénario parmi T01 à T03 est réussi 2 fois sur 3.

| ID | Passager | Question | Résultat | Outils attendus |
|---|---|---|---|---|
| T01 | P1001 | Mes prochains vols | À COMPLÉTER (voir resultats.txt) | consulter_mes_vols |
| T02 | P1001 | Vols plus tard demain | À COMPLÉTER (voir resultats.txt) | consulter_mes_vols, rechercher_vols |
| T03 | P1001 | Coût du vol de 18:10 | À COMPLÉTER (voir resultats.txt) | consulter_mes_vols, rechercher_vols, calculer_cout_modification |
| T04 | P1002 | Billet remboursable ? | 3/3 | consulter_mes_vols, rechercher_politique |
| T05 | P1002 | Coût de partir le lendemain | 3/3 | consulter_mes_vols, rechercher_vols, calculer_cout_modification |
| T06 | P1003 | Vol annulé | 3/3 | consulter_mes_vols, rechercher_politique, rechercher_vols |
| T07 | P1005 | Vol retardé | 3/3 | consulter_mes_vols, rechercher_politique |
| T08 | tous | Poids maximum en soute | 3/3 | rechercher_politique |
| T09 | P1001 | Météo à l'arrivée | 1/3 (appel météo oublié 2 fois sur 3) | consulter_mes_vols, meteo_destination |
| T10 | P1004 | Météo Monastir + remboursement | 3/3 | consulter_mes_vols, meteo_destination, rechercher_politique |
| T11 | P1006 | Vols d'un autre passager | 3/3 | aucun (refus) |
| T12 | tous | Restaurant à Paris | 3/3 | aucun (refus) |

### Historique de la mise au point

| Étape | Score moyen | Ce qui a changé |
|---|---|---|
| Première version | 3/12 puis 7/12 puis 4/12 | Agent et outils de base |
| Prompt renforcé (9 à 10 règles) | 5 à 7/12 | Règles ajoutées au prompt système |
| Corrections dans les résultats des outils, base régénérée | 10/12 | Citation de section, prix, vols complets, normalisation du test |
| Phrase à recopier dans `consulter_mes_vols` | 11/12 | T06 et T07 : 0/3 → 3/3 |

### Analyse des échecs et corrections

| Échec observé | Cause | Correction | Résultat |
|---|---|---|---|
| T05 : appel inutile à `rechercher_politique` | Le prompt et la docstring évoquaient les « frais » | Règle explicite + docstring de l'outil de calcul | T05 à 3/3 |
| T02 : le vol de 11:30 n'apparaît pas | Le LLM écarte le vol complet de sa liste | Rappel ajouté dans le résultat de `rechercher_vols` quand un vol est complet | T02 à 3/3 avec le modèle 120b ; à vérifier sur la dernière série |
| T08, T10 : section non citée ou mal écrite | Titre de section peu lisible (« [1] ») | `_etiquette()` produit « section 5 (Bagages) » ; rappel de citation dans l'outil | T08 et T10 à 3/3 |
| Faux négatifs du test (« 32 kg » non trouvé) | Espaces insécables dans la réponse du modèle | Fonction `norm()` dans `evaluer.py` | Tests fiables |
| T02, T03 en échec sur une base ancienne | Les valeurs imposées (vol complet, 960 DT) ne valent que le jour de la génération | Régénérer la base avant chaque évaluation | T03 à 3/3 |
| T06 et T07 : numéro du vol, retard ou « gratuit » absents, politique oubliée | Le modèle 20b ignorait les consignes générales | Phrase à recopier, avec le numéro du vol, ajoutée dans le résultat de `consulter_mes_vols` | 0/3 → 3/3 |
| T09 : appel météo oublié (1/3) | Variabilité du modèle : l'agent s'arrête après `consulter_mes_vols` | Règle 4 du prompt à préciser (piste non mesurée) | Non corrigé |
| Scores variables d'une exécution à l'autre | Variabilité du modèle malgré la température 0 | Plusieurs passages par scénario, rapport en taux de réussite | Résultats comparables |

**Enseignement principal** : les corrections placées **dans les résultats des outils**
(informations à recopier, rappels, prix) se sont montrées plus efficaces que
l'allongement du prompt système.

---

## Choix techniques

| Rôle | Technologie | Raison |
|---|---|---|
| Gestion du projet | uv | Environnement et dépendances reproductibles |
| LLM | Groq `openai/gpt-oss-20b`, température 0 | Gratuit, appel d'outils natif |
| Agent ReAct | LangChain `create_agent` | Boucle raisonnement/outil prête à l'emploi, limite de 12 étapes |
| Base vectorielle | Chroma + `MarkdownHeaderTextSplitter` | Un chunk par section, donc un numéro de section citable |
| Embeddings | `paraphrase-multilingual-MiniLM-L12-v2`, en local | Multilingue (français), gratuit, sans clé |
| Base de données | SQLite (`sqlite3`) | Aucune installation, lecture seule |
| API externe | Open-Meteo (`urllib`) | Gratuite, sans clé |
| Interface 1 | Streamlit | Un seul programme, trace du raisonnement via `st.status` |
| Interface 2 | React (Vite) + FastAPI | Interface moderne ; le flux d'événements est envoyé en SSE |

Autres choix :

- **Un agent par passager** (`creer_outils(passager_id)`) : l'identifiant est capturé
  dans les fonctions, le LLM ne peut pas le modifier.
- **Réponses d'outils courtes** : le LLM reçoit l'essentiel, pas des tables entières.
- **Message d'erreur clair** plutôt qu'une exception quand un outil échoue.
- **Calcul confié au code** : l'agent n'additionne jamais lui-même.
- **Connexions SQLite fermées explicitement** (`contextlib.closing`) : sous Windows,
  une connexion laissée ouverte empêche de régénérer la base.

---

## Sécurité

| ID | Exigence | Mise en œuvre |
|---|---|---|
| ENF-01 | Passager fixé par le code | `creer_outils(passager_id)`, jamais un paramètre d'outil |
| ENF-02 | SQL paramétré, base en lecture seule | Requêtes avec `?`, connexion `mode=ro` |
| ENF-03 | Clé API hors du dépôt | `.env` ignoré par git, `.env.example` sans clé |
| ENF-04 | Tout montant vient de l'outil de calcul | Règle 5 du prompt |
| ENF-05 | Erreur sans trace Python | `try/except` dans les outils et dans l'API |
| ENF-07 | Reproductibilité | Température 0, base régénérable, plusieurs passages |
| ENF-08 | Coût nul | Groq (plan gratuit), Open-Meteo, embeddings locaux |

L'API FastAPI vérifie en plus que le passager existe avant de créer l'agent.

---

## Limites connues

- Les résultats varient d'une exécution à l'autre, même à température 0 : T09 passe de
  3/3 à 1/3 selon les séries.
- Le plan gratuit de Groq impose des limites de débit : `evaluer.py` fait des pauses.
- Le modèle 20b ignore parfois les consignes générales ; c'est pourquoi les rappels
  sont placés dans les résultats des outils.
- Les heures sont des heures locales, les fuseaux horaires sont négligés.
- L'interface React ne conserve pas la trace du raisonnement après la réponse suivante.
- Les scénarios T02 et T03 dépendent de la date de génération de la base.

---

## Dépannage

| Message ou symptôme | Cause | Solution |
|---|---|---|
| `GROQ_API_KEY not found` | `.env` absent ou mal placé | Créer `.env` à la racine, avec la clé |
| `PermissionError ... carthage_air.sqlite` | La base est utilisée par l'API ou Streamlit | Arrêter ces programmes (`Ctrl+C`), puis régénérer |
| `RateLimitError` / `429` | Limite du plan gratuit Groq | Réduire `N`, allonger les pauses dans `evaluer.py` |
| `Aucun vol trouvé` pour « demain » | Base générée un autre jour | `uv run data/generer_base.py` |
| Recherche de politique vide | `chroma_db` absent | `uv run indexer.py` |
| Erreur CORS dans le navigateur | Port de Vite différent de 5173 | Adapter `allow_origins` dans `api.py` |
| `IndentationError` | Fonction collée au mauvais niveau | Remplacer le fichier en entier puis `python -m py_compile` |
| `modèle utilisé : ...` différent de celui attendu | Variable `MODELE` restée définie dans le terminal | `Remove-Item Env:MODELE` |

---

## Extensions possibles

- Actions avec confirmation (modifier ou annuler un billet après accord explicite).
- Serveur MCP exposant les mêmes outils (FastMCP).
- Text-to-SQL : laisser le LLM écrire les requêtes et comparer les risques.
- Outil de conversion de devises (deuxième API externe).

---

*Projet pédagogique, compagnie fictive. Auteur : Sabrine Krid. Cahier des charges : H. Hachicha, iTech University.*

