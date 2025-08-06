# API Tennis Statistics

API Django REST Framework pour accéder aux données de tennis scrapées depuis Tennis Abstract.

## 🚀 Installation et démarrage

### Prérequis
- Python 3.8+
- PostgreSQL avec la base de données `tennis_stats`
- Environnement virtuel activé

### Installation
```bash
# Installer les dépendances
pip install django djangorestframework django-cors-headers

# Créer les migrations (si nécessaire)
python manage.py makemigrations

# Appliquer les migrations
python manage.py migrate --run-syncdb

# Démarrer le serveur
python manage.py runserver 8000
```

## 🔐 Authentification par API Key

L'API utilise un système d'authentification simple basé sur les API keys configurées dans `config/config.yaml`.

### Configuration des API Keys

Dans le fichier `config/config.yaml`, ajoutez la section API :

```yaml
# Configuration de l'API
api:
  # API keys autorisées (liste des clés valides)
  api_keys:
    - "tennis_api_key_2024_dev"
    - "tennis_api_key_2024_prod"
    - "tennis_api_key_test"
  
  # Exiger une API key (true = obligatoire, false = optionnelle en développement)
  api_key_required: false
```

### Utilisation des API Keys

Vous pouvez fournir l'API key de plusieurs façons :

#### 1. Header X-API-Key
```bash
curl -H "X-API-Key: tennis_api_key_2024_dev" http://localhost:8000/api/players/
```

#### 2. Paramètre de requête
```bash
curl "http://localhost:8000/api/players/?api_key=tennis_api_key_2024_dev"
```

#### 3. Bearer Token
```bash
curl -H "Authorization: Bearer tennis_api_key_2024_dev" http://localhost:8000/api/players/
```

### Mode Développement

En mode développement (`DEBUG=True` et `api_key_required=false`), l'API key est optionnelle pour faciliter les tests.

## 📚 Endpoints de l'API

### 1. Page d'accueil
**GET** `/api/`
- Affiche la documentation et les endpoints disponibles

### 2. Liste des joueurs
**GET** `/api/players/`

**Paramètres optionnels :**
- `gender` : Filtrer par genre (`M` ou `F`)
- `search` : Rechercher par nom
- `page` : Numéro de page pour la pagination

**Exemple :**
```bash
# Tous les joueurs
GET /api/players/

# Joueurs femmes seulement
GET /api/players/?gender=F

# Recherche par nom
GET /api/players/?search=Novak

# Pagination
GET /api/players/?page=2
```

**Réponse :**
```json
{
    "count": 1000,
    "next": "http://localhost:8000/api/players/?page=2",
    "previous": null,
    "results": [
        {
            "id": 1,
            "first_name": "Novak",
            "last_name": "Djokovic",
            "player_url": "http://localhost:8000/api/players/1/",
            "gender": "M",
            "atp_rank": 1
        }
    ]
}
```

### 3. Détails d'un joueur
**GET** `/api/players/{id}/`

**Exemple :**
```bash
GET /api/players/1/
```

**Réponse :**
```json
{
    "id": 1,
    "first_name": "Novak",
    "last_name": "Djokovic",
    "full_name": "Novak Djokovic",
    "gender": "M",
    "gender_display": "Homme",
    "age": 36,
    "elo_rating": "2345.67",
    "atp_rank": 1,
    "log_diff": "0.5",
    "plays": "right",
    "plays_display": "Droitier",
    "coached_by": "Marian Vajda",
    "created_at": "2025-01-01T00:00:00Z",
    "updated_at": "2025-01-01T00:00:00Z",
    "recent_matches": [
        {
            "id": 123,
            "opponent_name": "Carlos Alcaraz",
            "match_date": "2025-07-15",
            "tournament": "Wimbledon",
            "surface": "Grass",
            "round": "Final",
            "result": "W",
            "result_display": "Victoire",
            "score": "6-4, 6-3, 6-4"
        }
    ],
    "season_stats": [
        {
            "year": 2025,
            "matches_played": 45,
            "wins": 38,
            "losses": 7,
            "win_percentage": "84.44"
        }
    ],
    "surface_stats": [
        {
            "surface": "Hard",
            "matches_played": 20,
            "wins": 18,
            "losses": 2,
            "win_percentage": "90.00"
        }
    ],
    "head_to_head": [
        {
            "opponent_name": "Rafael Nadal",
            "meetings": 59,
            "wins": 30,
            "losses": 29,
            "win_percentage": "50.85"
        }
    ]
}
```

### 4. Comparaison de joueurs
**GET** `/api/compare/`

**Paramètres requis :**
- `player1` : ID du premier joueur
- `player2` : ID du deuxième joueur
- `surface` : Type de surface (`Grass`, `Carpet`, `Clay`, `Hard`)

**Exemple :**
```bash
GET /api/compare/?player1=1&player2=2&surface=Hard
```

**Réponse :**
```json
{
    "player1": {
        "id": 1,
        "full_name": "Novak Djokovic",
        "atp_rank": 1,
        "elo_rating": "2345.67"
    },
    "player2": {
        "id": 2,
        "full_name": "Carlos Alcaraz",
        "atp_rank": 2,
        "elo_rating": "2320.45"
    },
    "surface": "Hard",
    "surface_stats_player1": {
        "surface": "Hard",
        "matches_played": 20,
        "wins": 18,
        "losses": 2,
        "win_percentage": "90.00"
    },
    "surface_stats_player2": {
        "surface": "Hard",
        "matches_played": 15,
        "wins": 12,
        "losses": 3,
        "win_percentage": "80.00"
    },
    "recent_form_player1": [
        {
            "opponent": "Carlos Alcaraz",
            "result": "W",
            "tournament": "US Open",
            "date": "2025-07-15",
            "surface": "Hard"
        }
    ],
    "recent_form_player2": [
        {
            "opponent": "Novak Djokovic",
            "result": "L",
            "tournament": "US Open",
            "date": "2025-07-15",
            "surface": "Hard"
        }
    ],
    "predicted_winner": "Novak Djokovic",
    "confidence_score": 85.5,
    "comparison_details": {
        "ranking_advantage": "Novak Djokovic (classé #1)",
        "surface_advantage": "Novak Djokovic (90.0% vs 80.0%)",
        "recent_form_advantage": "Novak Djokovic (100.0% vs 0.0%)",
        "h2h_advantage": "Novak Djokovic (60.0% des confrontations)",
        "scores": {
            "Novak Djokovic": 85,
            "Carlos Alcaraz": 15
        }
    }
}
```

## 🧠 Algorithme de prédiction

L'algorithme de comparaison prend en compte 4 facteurs principaux :

1. **Classement ATP (30%)** : Le joueur mieux classé reçoit des points
2. **Statistiques sur la surface (40%)** : Comparaison des pourcentages de victoires
3. **Forme récente (20%)** : Performance sur les 5 derniers matchs
4. **Head-to-head (10%)** : Historique des confrontations directes

Le score de confiance varie de 0 à 95% (maximum pour éviter une certitude absolue).

## 🔧 Configuration

L'API utilise la même configuration que le scraper principal :
- Base de données PostgreSQL configurée dans `config/config.yaml`
- Modèles Django mappés sur les tables existantes
- Pagination automatique (50 résultats par page)

## 🌐 CORS

L'API est configurée pour accepter les requêtes cross-origin (CORS) pour faciliter l'intégration avec des applications frontend.

## 📝 Exemples d'utilisation

### JavaScript (Fetch API)
```javascript
// Récupérer la liste des joueurs avec API key
fetch('/api/players/', {
    headers: {
        'X-API-Key': 'tennis_api_key_2024_dev'
    }
})
.then(response => response.json())
.then(data => console.log(data));

// Comparer deux joueurs avec API key
fetch('/api/compare/?player1=1&player2=2&surface=Hard&api_key=tennis_api_key_2024_dev')
.then(response => response.json())
.then(data => console.log(data.predicted_winner));
```

### Python (requests)
```python
import requests

# Configuration
API_KEY = "tennis_api_key_2024_dev"
BASE_URL = "http://localhost:8000/api"

# Liste des joueurs avec API key
headers = {'X-API-Key': API_KEY}
response = requests.get(f'{BASE_URL}/players/', headers=headers)
players = response.json()

# Comparaison avec API key
response = requests.get(f'{BASE_URL}/compare/', 
                       params={'player1': 1, 'player2': 2, 'surface': 'Hard'},
                       headers=headers)
comparison = response.json()
print(f"Gagnant prédit: {comparison['predicted_winner']}")
```

## 🚨 Gestion d'erreurs

L'API retourne des codes d'état HTTP appropriés :
- `200` : Succès
- `400` : Paramètres manquants ou invalides
- `401` : API key manquante ou invalide
- `404` : Joueur non trouvé
- `500` : Erreur serveur

Les erreurs incluent des messages descriptifs en français.

## 🧪 Tests

### Test de l'API complète
```bash
python test_api.py
```

### Test de l'authentification par API key
```bash
python test_api_key.py
``` 