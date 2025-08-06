# Optimisations de Performance du Scraper Tennis

## Problème Initial

Le scraper était très lent lors de la récupération des détails des joueurs, prenant environ **2 minutes par joueur**. Les principales causes de cette lenteur étaient :

1. **Initialisation répétée de Selenium** : Le driver Chrome était créé et détruit pour chaque joueur
2. **Délais d'attente excessifs** : `time.sleep(5)` et `time.sleep(3)` dans Selenium
3. **Timeouts WebDriverWait trop longs** : 30 secondes pour chaque tableau
4. **Délai entre requêtes élevé** : 3 secondes entre chaque requête
5. **Pas de cache** : Même page récupérée plusieurs fois

## Optimisations Implémentées

### 1. Driver Selenium Réutilisable

**Avant :**
```python
# Driver créé et détruit pour chaque joueur
driver = webdriver.Chrome(service=service, options=chrome_options)
# ... scraping ...
driver.quit()
```

**Après :**
```python
# Driver initialisé une seule fois et réutilisé
def _init_selenium_driver(self):
    if self.driver_initialized and self.driver:
        return self.driver
    # ... initialisation ...
    self.driver_initialized = True
```

**Gain :** Économie de ~10-15 secondes par joueur (temps d'initialisation de Chrome)

### 2. Cache de Pages

**Nouveau système de cache :**
```python
def _get_cached_page(self, url: str) -> Optional[BeautifulSoup]:
    if url in self.page_cache:
        cached_time, soup = self.page_cache[url]
        if time.time() - cached_time < self.cache_timeout:
            return soup
    return None

def _cache_page(self, url: str, soup: BeautifulSoup):
    self.page_cache[url] = (time.time(), soup)
```

**Gain :** Évite les requêtes HTTP répétées pour les mêmes pages

### 3. Réduction des Délais d'Attente

**Avant :**
```python
time.sleep(5)  # Attente page chargée
wait = WebDriverWait(driver, 30)  # Timeout 30s
time.sleep(3)  # Attente données chargées
```

**Après :**
```python
time.sleep(2)  # Attente page chargée (réduit de 5 à 2s)
wait = WebDriverWait(driver, 15)  # Timeout 15s (réduit de 30 à 15s)
time.sleep(1)  # Attente données chargées (réduit de 3 à 1s)
```

**Gain :** Économie de ~5-10 secondes par joueur

### 4. Optimisation de la Détection des Éléments

**Avant :**
```python
# Attendre systématiquement chaque tableau
for table_selector in tables_to_find:
    table = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, table_selector)))
```

**Après :**
```python
# Essayer de trouver immédiatement, puis attendre si nécessaire
for table_selector in tables_to_find:
    try:
        table = driver.find_element(By.CSS_SELECTOR, table_selector)
        # Trouvé immédiatement
    except:
        # Attendre avec timeout réduit
        table = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, table_selector)))
```

**Gain :** Économie de ~5-15 secondes par joueur

### 5. Configuration Chrome Optimisée

**Nouvelles options Chrome :**
```python
chrome_options.add_argument("--disable-images")  # Désactiver les images
chrome_options.add_argument("--disable-extensions")  # Désactiver les extensions
chrome_options.add_argument("--disable-plugins")  # Désactiver les plugins
chrome_options.add_argument("--disable-background-timer-throttling")
chrome_options.add_argument("--disable-backgrounding-occluded-windows")
chrome_options.add_argument("--disable-renderer-backgrounding")
```

**Gain :** Réduction de la consommation mémoire et accélération du chargement

### 6. Réduction des Délais de Configuration

**Avant :**
```yaml
request_delay: 3  # secondes
page_timeout: 30  # secondes
max_retries: 5
```

**Après :**
```yaml
request_delay: 1  # secondes (réduit de 3 à 1)
page_timeout: 20  # secondes (réduit de 30 à 20)
max_retries: 3  # réduit de 5 à 3
```

**Gain :** Économie de ~2 secondes par joueur

## Résultats Attendus

### Améliorations de Performance

1. **Temps par joueur :** Réduction de ~120s à ~20-40s (amélioration de 67-83%)
2. **Utilisation Selenium :** Réduction grâce au driver réutilisable
3. **Cache hits :** Évite les requêtes répétées
4. **Stabilité :** Moins d'erreurs grâce aux timeouts optimisés

### Métriques de Suivi

Le scraper optimisé inclut maintenant des métriques de performance :

```python
self.stats = {
    'selenium_usage': 0,  # Nombre d'utilisations de Selenium
    'cache_hits': 0,      # Nombre de hits du cache
    'response_time': 0,   # Temps de réponse moyen
    'errors_count': 0     # Nombre d'erreurs
}
```

## Tests de Performance

### Scripts de Test

1. **`test_performance.py`** : Test complet des performances
2. **`compare_performance.py`** : Comparaison avant/après

### Utilisation

```bash
# Test de performance
python test_performance.py

# Comparaison avec l'ancien système
python compare_performance.py
```

### Métriques Mesurées

- Temps moyen par joueur
- Nombre d'utilisations de Selenium
- Hits du cache
- Nombre d'erreurs
- Données récupérées (matchs, stats, etc.)

## Recommandations d'Utilisation

### Pour un Scraping Complet

1. **Lancer le test de performance d'abord :**
   ```bash
   python test_performance.py
   ```

2. **Vérifier les résultats :**
   - Temps moyen par joueur < 60s
   - Nombre d'erreurs = 0
   - Cache hits > 0

3. **Lancer le scraping complet :**
   ```bash
   python run_scraper.py --gender M --limit 10
   ```

### Monitoring

Surveiller les métriques suivantes :
- **Temps par joueur** : Doit être < 60s
- **Utilisations Selenium** : Doit être minimisé
- **Cache hits** : Doit être > 0 pour les pages répétées
- **Erreurs** : Doit être = 0

## Maintenance

### Nettoyage du Cache

Le cache se nettoie automatiquement :
- **Timeout** : 5 minutes par entrée
- **Taille maximale** : 50 entrées
- **Nettoyage automatique** : Suppression des entrées les plus anciennes

### Nettoyage des Ressources

```python
scraper.cleanup()  # Nettoie driver, session, cache
```

## Limitations

1. **Mémoire** : Le cache consomme de la mémoire (limité à 50 entrées)
2. **Stabilité** : Le driver Selenium peut planter après plusieurs heures
3. **Rate Limiting** : Les optimisations peuvent déclencher plus de 429 errors

## Améliorations Futures

1. **Pool de drivers Selenium** : Pour la parallélisation
2. **Cache persistant** : Sauvegarde du cache sur disque
3. **Scraping asynchrone** : Utilisation d'asyncio/aiohttp
4. **Proxy rotation** : Pour éviter le rate limiting 