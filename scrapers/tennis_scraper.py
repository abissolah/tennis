"""
Module principal de scraping pour Tennis Abstract
"""

import requests
import time
import random
import logging
from typing import Dict, List, Optional, Tuple
from datetime import datetime, date
from bs4 import BeautifulSoup
import re
from urllib.parse import urljoin, urlparse
import yaml

from utils.email_alerter import EmailAlerter
from utils.database_manager import DatabaseManager

logger = logging.getLogger(__name__)

class TennisScraper:
    """Classe principale pour le scraping de Tennis Abstract"""
    
    def __init__(self, config_path: str = "config/config.yaml"):
        """Initialise le scraper avec la configuration"""
        self.config = self._load_config(config_path)
        self.scraping_config = self.config.get('scraping', {})
        self.urls_config = self.config.get('urls', {})
        
        # Initialiser les composants
        self.email_alerter = EmailAlerter(config_path)
        self.db_manager = DatabaseManager(config_path)
        
        # Session HTTP avec retry et headers
        self.session = self._create_session()
        
        # Driver Selenium réutilisable pour optimiser les performances
        self.driver = None
        self.driver_initialized = False
        
        # Cache pour éviter les requêtes répétées
        self.page_cache = {}
        self.cache_timeout = 300  # 5 minutes
        
        # Compteurs pour le monitoring
        self.stats = {
            'players_scraped': 0,
            'matches_scraped': 0,
            'errors_count': 0,
            'response_time': 0,
            'database_operations': 0,
            'selenium_usage': 0,
            'cache_hits': 0
        }
        
    def _load_config(self, config_path: str) -> Dict:
        """Charge la configuration depuis le fichier YAML"""
        try:
            with open(config_path, 'r', encoding='utf-8') as file:
                return yaml.safe_load(file)
        except Exception as e:
            logger.error(f"Erreur lors du chargement de la configuration: {e}")
            return {}
    
    def _create_session(self) -> requests.Session:
        """Crée une session HTTP avec les paramètres appropriés"""
        session = requests.Session()
        
        # Headers pour éviter la détection
        user_agents = self.scraping_config.get('user_agents', [])
        if user_agents:
            session.headers.update({
                'User-Agent': random.choice(user_agents),
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
                'Accept-Encoding': 'gzip, deflate',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
            })
        
        return session
    
    def _init_selenium_driver(self):
        """Initialise le driver Selenium de manière optimisée"""
        if self.driver_initialized and self.driver:
            return self.driver
            
        try:
            from selenium import webdriver
            from selenium.webdriver.common.by import By
            from selenium.webdriver.support.ui import WebDriverWait
            from selenium.webdriver.support import expected_conditions as EC
            from selenium.webdriver.chrome.options import Options
            from selenium.webdriver.chrome.service import Service
            from webdriver_manager.chrome import ChromeDriverManager
        except ImportError:
            logger.error("Selenium non installé, impossible de récupérer les données dynamiques")
            return None
        
        try:
            # Récupérer la configuration Selenium
            selenium_config = self.scraping_config.get('selenium', {})
            
            # Configuration optimisée du driver Chrome
            chrome_options = Options()
            
            # Mode headless si configuré
            if selenium_config.get('headless', True):
                chrome_options.add_argument("--headless")
            
            # Arguments de base
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--disable-gpu")
            chrome_options.add_argument("--disable-extensions")
            chrome_options.add_argument("--disable-plugins")
            
            # Désactiver les images si configuré
            if selenium_config.get('disable_images', True):
                chrome_options.add_argument("--disable-images")
            
            # Garder JavaScript pour les données dynamiques
            if selenium_config.get('disable_javascript', False):
                chrome_options.add_argument("--disable-javascript")
            
            # Taille de fenêtre
            window_size = selenium_config.get('window_size', '1920,1080')
            chrome_options.add_argument(f"--window-size={window_size}")
            
            # User agent
            user_agent = random.choice(self.scraping_config.get('user_agents', ['']))
            if user_agent:
                chrome_options.add_argument(f"--user-agent={user_agent}")
            
            # Optimisations de performance
            chrome_options.add_argument("--disable-background-timer-throttling")
            chrome_options.add_argument("--disable-backgrounding-occluded-windows")
            chrome_options.add_argument("--disable-renderer-backgrounding")
            chrome_options.add_argument("--disable-features=TranslateUI")
            chrome_options.add_argument("--disable-ipc-flooding-protection")
            
            # Supprimer les messages d'erreur et avertissements
            chrome_options.add_argument("--disable-logging")
            chrome_options.add_argument("--log-level=3")
            chrome_options.add_argument("--silent")
            chrome_options.add_argument("--disable-gcm")
            chrome_options.add_argument("--disable-push-api")
            chrome_options.add_argument("--disable-notifications")
            chrome_options.add_argument("--disable-default-apps")
            chrome_options.add_experimental_option("excludeSwitches", ["enable-logging"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            
            # Initialiser le driver
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            
            # Configurer les timeouts depuis la configuration
            page_load_timeout = selenium_config.get('page_load_timeout', 20)
            implicit_wait = selenium_config.get('implicit_wait', 2)
            
            self.driver.set_page_load_timeout(page_load_timeout)
            self.driver.implicitly_wait(implicit_wait)
            
            self.driver_initialized = True
            logger.info("Driver Selenium initialisé avec optimisations de performance")
            return self.driver
            
        except Exception as e:
            logger.error(f"Erreur lors de l'initialisation du driver Selenium: {e}")
            return None
    
    def _cleanup_selenium_driver(self):
        """Nettoie le driver Selenium"""
        if self.driver:
            try:
                self.driver.quit()
            except Exception as e:
                logger.warning(f"Erreur lors de la fermeture du driver Selenium: {e}")
            finally:
                self.driver = None
                self.driver_initialized = False
    
    def _get_cached_page(self, url: str) -> Optional[BeautifulSoup]:
        """Récupère une page depuis le cache si elle existe et n'est pas expirée"""
        if url in self.page_cache:
            cached_time, soup = self.page_cache[url]
            if time.time() - cached_time < self.cache_timeout:
                self.stats['cache_hits'] += 1
                logger.debug(f"Page récupérée depuis le cache: {url}")
                return soup
            else:
                # Supprimer l'entrée expirée
                del self.page_cache[url]
        return None
    
    def _cache_page(self, url: str, soup: BeautifulSoup):
        """Met en cache une page avec son timestamp"""
        self.page_cache[url] = (time.time(), soup)
        # Limiter la taille du cache
        if len(self.page_cache) > 50:
            # Supprimer les entrées les plus anciennes
            oldest_url = min(self.page_cache.keys(), key=lambda k: self.page_cache[k][0])
            del self.page_cache[oldest_url]
    
    def _make_request(self, url: str, retry_count: int = 0) -> Optional[requests.Response]:
        """Effectue une requête HTTP avec gestion des erreurs et retry"""
        max_retries = self.scraping_config.get('max_retries', 5)
        timeout = self.scraping_config.get('page_timeout', 60)  # Augmenté à 60s par défaut
        
        try:
            start_time = time.time()
            response = self.session.get(url, timeout=timeout)
            response_time = time.time() - start_time
            
            self.stats['response_time'] = response_time
            
            if response.status_code == 200:
                logger.debug(f"Requête réussie vers {url} en {response_time:.2f}s")
                return response
            elif response.status_code == 429:
                # Erreur de rate limiting - attendre plus longtemps
                self.stats['errors_count'] += 1
                logger.warning(f"Rate limiting détecté (429) pour {url}")
                
                if retry_count < max_retries:
                    # Attendre plus longtemps pour les erreurs 429
                    wait_time = 30 + (retry_count * 30) + random.uniform(0, 10)
                    logger.info(f"Attente de {wait_time:.1f}s pour éviter le rate limiting (retry {retry_count + 1}/{max_retries})")
                    time.sleep(wait_time)
                    return self._make_request(url, retry_count + 1)
                else:
                    logger.error(f"Trop d'erreurs 429 pour {url} après {max_retries} tentatives")
                    return None
            else:
                self.stats['errors_count'] += 1
                logger.error(f"Erreur HTTP {response.status_code} pour {url}")
                return None
                
        except requests.exceptions.Timeout:
            self.stats['errors_count'] += 1
            logger.error(f"Timeout pour {url}")
            if retry_count < max_retries:
                wait_time = 5 + (retry_count * 5)
                logger.info(f"Retry {retry_count + 1}/{max_retries} après {wait_time}s")
                time.sleep(wait_time)
                return self._make_request(url, retry_count + 1)
            return None
        except Exception as e:
            self.stats['errors_count'] += 1
            logger.error(f"Erreur lors de la requête vers {url}: {e}")
            return None
    
    def _parse_player_name(self, name_element) -> Tuple[str, str, str]:
        """Parse le nom du joueur depuis l'élément HTML"""
        try:
            # Extraire le lien et le nom complet
            link = name_element.find('a')
            if not link:
                return None, None, None
                
            full_name = link.get_text(strip=True)
            player_url = urljoin(self.urls_config['base_url'], link.get('href', ''))
            
            # Séparer prénom et nom
            name_parts = full_name.split()
            if len(name_parts) >= 2:
                first_name = name_parts[0]
                last_name = ' '.join(name_parts[1:])
            else:
                first_name = full_name
                last_name = ""
            
            return first_name, last_name, full_name, player_url
            
        except Exception as e:
            logger.error(f"Erreur lors du parsing du nom: {e}")
            return None, None, None, None
    
    def _parse_numeric_value(self, value_str: str) -> Optional[float]:
        """Parse une valeur numérique depuis une chaîne"""
        if not value_str:
            return None
            
        try:
            # Nettoyer la chaîne
            cleaned = re.sub(r'[^\d.-]', '', value_str.strip())
            if cleaned:
                return float(cleaned)
        except (ValueError, TypeError):
            pass
        
        return None
    
    def _parse_break_points_saved(self, value_str: str) -> Optional[float]:
        """Parse les break points saved depuis une chaîne au format 'saved/total'"""
        if not value_str:
            return None
            
        try:
            # Format attendu: "2/5" ou "5/9"
            if '/' in value_str:
                parts = value_str.strip().split('/')
                if len(parts) == 2:
                    saved = int(parts[0])
                    total = int(parts[1])
                    if total > 0:
                        return (saved / total) * 100  # Convertir en pourcentage
            else:
                # Si ce n'est pas au format fraction, essayer de parser comme un pourcentage
                return self._parse_numeric_value(value_str)
        except (ValueError, TypeError):
            pass
        
        return None
    
    def scrape_players_list(self, gender: str) -> List[Dict]:
        """Scrape la liste des joueurs (ATP ou WTA)"""
        # Mapping du genre vers la clé d'URL
        gender_mapping = {
            'M': 'atp_players',
            'F': 'wta_players'
        }
        
        url_key = gender_mapping.get(gender)
        url = self.urls_config.get(url_key)
        if not url:
            logger.error(f"URL non trouvée pour le genre {gender}")
            return []
        
        logger.info(f"Début du scraping de la liste des joueurs {gender}")
        
        response = self._make_request(url)
        time.sleep(random.uniform(1.5, 3.5))  # Throttling après chaque requête
        if not response:
            return []
        
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Vérifier la structure HTML
        table = soup.select_one(self.scraping_config['selectors']['player_table'])
        if not table:
            self.email_alerter.alert_html_structure_changed(
                self.scraping_config['selectors']['player_table'], 1, 0
            )
            logger.error("Tableau des joueurs non trouvé")
            return []
        
        players = []
        rows = table.find_all('tr')[1:]  # Ignorer l'en-tête
        
        for row in rows:
            try:
                cells = row.find_all('td')
                if len(cells) < 6:
                    continue
                
                # Parser les données du joueur
                first_name, last_name, full_name, player_url = self._parse_player_name(cells[1])
                if not full_name:
                    continue
                
                player_data = {
                    'first_name': first_name,
                    'last_name': last_name,
                    'full_name': full_name,
                    'player_url': player_url,
                    'gender': gender,
                    'age': self._parse_numeric_value(cells[2].get_text()),
                    'elo_rating': self._parse_numeric_value(cells[3].get_text()),
                    'atp_rank': self._parse_numeric_value(cells[15].get_text()) if len(cells) > 15 else None,
                    'log_diff': self._parse_numeric_value(cells[16].get_text()) if len(cells) > 16 else None
                }
                
                players.append(player_data)
                
            except Exception as e:
                logger.error(f"Erreur lors du parsing d'une ligne: {e}")
                continue
        
        logger.info(f"{len(players)} joueurs trouvés pour {gender}")
        return players
    
    def scrape_player_details(self, player_data: Dict) -> Dict:
        """Scrape les détails d'un joueur depuis sa page personnelle"""
        if not player_data.get('player_url'):
            return player_data
        
        logger.debug(f"Scraping des détails pour {player_data['full_name']}")
        
        # Vérifier le cache d'abord
        cached_soup = self._get_cached_page(player_data['player_url'])
        if cached_soup:
            soup = cached_soup
            logger.debug(f"Utilisation du cache pour {player_data['full_name']}")
        else:
            # Essayer d'abord avec requests (plus rapide)
            response = self._make_request(player_data['player_url'])
            time.sleep(random.uniform(1.5, 3.5))  # Throttling après chaque requête
            if not response:
                return player_data
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Mettre en cache la page
            self._cache_page(player_data['player_url'], soup)
        
        # Les données détaillées sont toujours chargées dynamiquement par JavaScript
        # Utiliser Selenium directement pour une meilleure performance
        logger.debug(f"Récupération des données détaillées pour {player_data['full_name']} avec Selenium")
        return self._scrape_with_selenium(player_data)
        
        return player_data
    
    def _scrape_with_selenium(self, player_data: Dict) -> Dict:
        """Scrape les détails d'un joueur avec Selenium pour les données dynamiques"""
        self.stats['selenium_usage'] += 1
        try:
            from selenium.webdriver.common.by import By
            from selenium.webdriver.support.ui import WebDriverWait
            from selenium.webdriver.support import expected_conditions as EC
            from selenium.common.exceptions import TimeoutException, NoSuchElementException
            
            driver = self._init_selenium_driver()
            if not driver:
                logger.error("Impossible d'initialiser le driver Selenium pour le scraping dynamique.")
                return player_data
            
            # Charger la page
            logger.debug(f"Chargement de la page avec Selenium: {player_data['player_url']}")
            driver.get(player_data['player_url'])
            
            # Attendre que la page soit chargée
            wait = WebDriverWait(driver, 30)
            
            # Attendre que le contenu principal soit chargé
            try:
                wait.until(EC.presence_of_element_located((By.TAG_NAME, "body")))
                time.sleep(1)  # Réduit de 3 à 1 seconde
            except TimeoutException:
                logger.error("Timeout lors du chargement de la page")
                return player_data
            
            # Extraire les informations de base (main dominante, etc.)
            self._extract_basic_info_selenium(driver, player_data)
            
            # Récupérer les données des tableaux avec des sélecteurs corrects
            matches = self._scrape_recent_matches_selenium(driver, player_data)
            player_data['recent_matches'] = matches
            logger.info(f"Récupéré {len(matches)} matchs récents")
            
            season_stats = self._scrape_season_stats_selenium(driver, player_data.get('id', 0))
            player_data['season_stats'] = season_stats
            logger.info(f"Récupéré {len(season_stats)} stats saisonnières")
            
            surface_stats = self._scrape_surface_stats_selenium(driver, player_data.get('id', 0))
            player_data['surface_stats'] = surface_stats
            logger.info(f"Récupéré {len(surface_stats)} stats par surface")
            
            h2h_stats = self._scrape_head_to_head_selenium(driver, player_data.get('id', 0))
            player_data['head_to_head'] = h2h_stats
            logger.info(f"Récupéré {len(h2h_stats)} head-to-head")
            
            return player_data
            
        except Exception as e:
            logger.error(f"Erreur lors du scraping Selenium: {e}")
            return player_data
    
    def _extract_basic_info_selenium(self, driver, player_data: Dict):
        """Extrait les informations de base d'un joueur avec Selenium"""
        basic_info = {}
        
        try:
            from selenium.webdriver.common.by import By
            from selenium.common.exceptions import NoSuchElementException
            
            # Main dominante - chercher dans le JavaScript de la page
            page_source = driver.page_source
            import re
            
            # Chercher la variable hand dans le JavaScript
            hand_match = re.search(r'var hand\s*=\s*["\']([RL])["\']', page_source)
            if hand_match:
                hand = hand_match.group(1)
                if hand == 'R':
                    basic_info['plays'] = 'right'
                elif hand == 'L':
                    basic_info['plays'] = 'left'
            
            # Si pas trouvé dans le JavaScript, chercher dans le HTML
            if 'plays' not in basic_info:
                try:
                    # Chercher des éléments contenant "right" ou "left"
                    elements = driver.find_elements(By.XPATH, "//*[contains(text(), 'right') or contains(text(), 'left')]")
                    for element in elements:
                        text = element.text.lower()
                        if 'right' in text:
                            basic_info['plays'] = 'right'
                            break
                        elif 'left' in text:
                            basic_info['plays'] = 'left'
                            break
                except NoSuchElementException:
                    pass
            
            # Entraîneur - chercher dans le texte de la page
            try:
                elements = driver.find_elements(By.XPATH, "//*[contains(text(), 'Coach') or contains(text(), 'coached')]")
                for element in elements:
                    text = element.text
                    if ':' in text:
                        coach_part = text.split(':')[-1].strip()
                        if coach_part and len(coach_part) > 2:
                            basic_info['coached_by'] = coach_part
                            break
            except NoSuchElementException:
                pass
            
            # Ajouter les infos de base au player_data
            player_data.update(basic_info)
            
            return basic_info
                
        except Exception as e:
            logger.error(f"Erreur lors de l'extraction des infos de base: {e}")
            return basic_info
    
    def _scrape_recent_matches_selenium(self, driver, player_data: Dict) -> List[Dict]:
        """Scrape les matchs récents d'un joueur avec Selenium"""
        matches = []
        player_id = player_data.get('id', 0)
        player_name = player_data.get('full_name', '')
        
        try:
            from selenium.webdriver.common.by import By
            from selenium.webdriver.support.ui import WebDriverWait
            from selenium.webdriver.support import expected_conditions as EC
            from selenium.common.exceptions import TimeoutException, NoSuchElementException
            
            # Attendre que la table des matchs soit présente
            wait = WebDriverWait(driver, 10)  # Réduit de 20 à 10 secondes
            
            # Essayer différents sélecteurs pour la table des matchs
            table_selectors = [
                "table#matches",
                "table.matches",
                "table[class*='match']",
                "table[class*='result']",
                "//table[contains(@class, 'match') or contains(@class, 'result')]",
                "//table[.//th[contains(text(), 'Date') or contains(text(), 'Tournament')]]"
            ]
            
            matches_table = None
            for selector in table_selectors:
                try:
                    if selector.startswith("//"):
                        # XPath selector
                        matches_table = wait.until(EC.presence_of_element_located((By.XPATH, selector)))
                    else:
                        # CSS selector
                        matches_table = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, selector)))
                    logger.debug(f"Table des matchs trouvée avec le sélecteur: {selector}")
                    break
                except TimeoutException:
                    continue
            
            if not matches_table:
                logger.warning("Aucune table des matchs trouvée")
                return matches
            
            # Attendre que les données soient chargées (réduit de 5 à 2 secondes)
            time.sleep(2)
            
            # Récupérer toutes les lignes de données
            rows = matches_table.find_elements(By.TAG_NAME, "tr")
            logger.debug(f"Trouvé {len(rows)} lignes dans la table des matchs")
            
            # Ignorer l'en-tête et traiter les lignes de données
            for i, row in enumerate(rows[1:], 1):  # Commencer à l'index 1 pour ignorer l'en-tête
                try:
                    cells = row.find_elements(By.TAG_NAME, "td")
                    if len(cells) < 6:
                        continue
                    
                    # Extraire les données selon la structure réelle
                    match_data = self._parse_match_row_selenium(cells, player_name, player_id)
                    if match_data:
                        matches.append(match_data)
                    
                except Exception as e:
                    logger.error(f"Erreur lors du parsing de la ligne {i}: {e}")
                    continue
            
        except Exception as e:
            logger.error(f"Erreur lors du scraping des matchs récents: {e}")
        
        return matches
    
    def _parse_match_row_selenium(self, cells, player_name: str, player_id: int) -> Optional[Dict]:
        """Parse une ligne de match depuis Selenium"""
        try:
            # Vérifier que nous avons assez de cellules
            if len(cells) < 7:
                logger.debug(f"Ligne de match ignorée: seulement {len(cells)} cellules (minimum 7 requis)")
                return None
            
            # Extraire les données de base avec vérification d'index
            match_date = self._parse_date_selenium(cells[0].text) if len(cells) > 0 else None
            tournament = cells[1].text.strip() if len(cells) > 1 else ""
            surface = cells[2].text.strip() if len(cells) > 2 else ""
            round_info = cells[3].text.strip() if len(cells) > 3 else ""
            
            # Extraire l'adversaire et le résultat (index 6)
            opponent_result_text = cells[6].text.strip() if len(cells) > 6 else ""
            result, opponent_name = self._parse_opponent_result_selenium(opponent_result_text, player_name)
            
            # Extraire les statistiques avec vérification d'index
            score = cells[7].text.strip() if len(cells) > 7 else ""
            
            # Statistiques optionnelles (peuvent ne pas être présentes)
            dominance_ratio = None
            ace_ratio = None
            double_fault_ratio = None
            first_serve_won_ratio = None
            second_serve_won_ratio = None
            break_points_saved = None
            match_time = None
            
            # Essayer d'extraire les stats selon la structure de la table
            if len(cells) > 8:
                dominance_ratio = self._parse_numeric_value(cells[8].text)
            if len(cells) > 9:
                ace_ratio = self._parse_numeric_value(cells[9].text)
            if len(cells) > 10:
                double_fault_ratio = self._parse_numeric_value(cells[10].text)
            if len(cells) > 12:
                first_serve_won_ratio = self._parse_numeric_value(cells[12].text)
            if len(cells) > 13:
                second_serve_won_ratio = self._parse_numeric_value(cells[13].text)
            if len(cells) > 14:
                break_points_saved = self._parse_break_points_saved(cells[14].text)
            if len(cells) > 15:
                match_time = cells[15].text.strip()
            
            return {
                'player_id': player_id,
                'match_date': match_date,
                'tournament': tournament,
                'surface': surface,
                'round': round_info,
                'opponent_name': opponent_name,
                'result': result,
                'score': score,
                'dominance_ratio': dominance_ratio,
                'ace_ratio': ace_ratio,
                'double_fault_ratio': double_fault_ratio,
                'first_serve_won_ratio': first_serve_won_ratio,
                'second_serve_won_ratio': second_serve_won_ratio,
                'break_points_saved': break_points_saved,
                'match_time': match_time
            }
            
        except Exception as e:
            logger.debug(f"Erreur lors du parsing d'une ligne de match: {e}")
            return None
    
    def _parse_opponent_result_selenium(self, opponent_result_text: str, player_name: str) -> Tuple[str, str]:
        """Parse l'adversaire et le résultat depuis le texte"""
        import re
        
        result = 'L'  # Par défaut
        opponent_name = ''
        
        # Extraire le nom de famille du joueur pour une comparaison plus précise
        player_last_name = player_name.split()[-1].lower()
        
        if ' d. ' in opponent_result_text:
            # Format: "(1)Jannik Sinner[ITA] d. (2)Alcaraz" ou "(2)Alcaraz d. (5)Taylor Fritz[USA]"
            parts = opponent_result_text.split(' d. ')
            left_part = parts[0]
            right_part = parts[1] if len(parts) > 1 else ''
            
            # Nettoyer les parties pour comparer avec le nom du joueur
            left_clean = re.sub(r'^\(\d+\)', '', left_part).strip()
            left_clean = re.sub(r'\[[A-Z]{3}\]$', '', left_clean).strip()
            right_clean = re.sub(r'^\(\d+\)', '', right_part).strip()
            right_clean = re.sub(r'\[[A-Z]{3}\]$', '', right_clean).strip()
            
            # Déterminer le résultat selon la position du nom du joueur
            if (player_name.lower() in left_clean.lower() or 
                player_last_name in left_clean.lower()):
                result = 'W'  # Le joueur a gagné (son nom est à gauche)
                opponent_name = right_clean
            elif (player_name.lower() in right_clean.lower() or 
                  player_last_name in right_clean.lower()):
                result = 'L'  # Le joueur a perdu (son nom est à droite)
                opponent_name = left_clean
            else:
                result = 'L'
                opponent_name = left_clean
                
        elif ' def. ' in opponent_result_text:
            # Format: "(2)Alcaraz def. (5)Taylor Fritz[USA]"
            parts = opponent_result_text.split(' def. ')
            left_part = parts[0]
            right_part = parts[1] if len(parts) > 1 else ''
            
            # Nettoyer les parties
            left_clean = re.sub(r'^\(\d+\)', '', left_part).strip()
            left_clean = re.sub(r'\[[A-Z]{3}\]$', '', left_clean).strip()
            right_clean = re.sub(r'^\(\d+\)', '', right_part).strip()
            right_clean = re.sub(r'\[[A-Z]{3}\]$', '', right_clean).strip()
            
            # Déterminer le résultat
            if (player_name.lower() in left_clean.lower() or 
                player_last_name in left_clean.lower()):
                result = 'W'  # Le joueur a gagné (son nom est à gauche)
                opponent_name = right_clean
            elif (player_name.lower() in right_clean.lower() or 
                  player_last_name in right_clean.lower()):
                result = 'L'  # Le joueur a perdu (son nom est à droite)
                opponent_name = left_clean
            else:
                result = 'W'  # Par défaut pour "def."
                opponent_name = right_clean
        else:
            # Format non reconnu, traiter comme une défaite par défaut
            result = 'L'
            opponent_name = opponent_result_text
            opponent_name = re.sub(r'^\(\d+\)', '', opponent_name).strip()
            opponent_name = re.sub(r'\[[A-Z]{3}\]$', '', opponent_name).strip()
        
        return result, opponent_name
    
    def _scrape_season_stats_selenium(self, driver, player_id: int) -> List[Dict]:
        """Scrape les statistiques saisonnières avec Selenium"""
        stats = []
        
        try:
            from selenium.webdriver.common.by import By
            from selenium.webdriver.support.ui import WebDriverWait
            from selenium.webdriver.support import expected_conditions as EC
            from selenium.common.exceptions import TimeoutException, NoSuchElementException
            
            # Chercher la table des stats saisonnières
            table_selectors = [
                "table[class*='season']",
                "table[class*='year']",
                "table[class*='stats']",
                "//table[.//th[contains(text(), 'Year') or contains(text(), 'Season')]]",
                "//table[.//th[contains(text(), 'Matches') or contains(text(), 'Wins')]]"
            ]
            
            stats_table = None
            for selector in table_selectors:
                try:
                    if selector.startswith("//"):
                        stats_table = driver.find_element(By.XPATH, selector)
                    else:
                        stats_table = driver.find_element(By.CSS_SELECTOR, selector)
                    logger.debug(f"Table des stats saisonnières trouvée avec: {selector}")
                    break
                except NoSuchElementException:
                    continue
            
            if not stats_table:
                logger.warning("Aucune table des stats saisonnières trouvée")
                return stats
            
            # Récupérer les lignes de données
            rows = stats_table.find_elements(By.TAG_NAME, "tr")
            
            for row in rows[1:]:  # Ignorer l'en-tête
                try:
                    cells = row.find_elements(By.TAG_NAME, "td")
                    if len(cells) < 10:
                        continue
                    
                    # Parser les sets (format: "64-26")
                    sets_text = cells[5].text.strip()
                    sets_won = None
                    sets_lost = None
                    if '-' in sets_text:
                        try:
                            sets_parts = sets_text.split('-')
                            sets_won = int(sets_parts[0])
                            sets_lost = int(sets_parts[1])
                        except (ValueError, IndexError):
                            pass
                    
                    # Parser les games (format: "502-364")
                    games_text = cells[7].text.strip()
                    games_won = None
                    games_lost = None
                    if '-' in games_text:
                        try:
                            games_parts = games_text.split('-')
                            games_won = int(games_parts[0])
                            games_lost = int(games_parts[1])
                        except (ValueError, IndexError):
                            pass
                    
                    # Parser les tiebreaks (format: "7-9")
                    tiebreaks_text = cells[9].text.strip()
                    tiebreaks_won = None
                    tiebreaks_lost = None
                    if '-' in tiebreaks_text:
                        try:
                            tiebreaks_parts = tiebreaks_text.split('-')
                            tiebreaks_won = int(tiebreaks_parts[0])
                            tiebreaks_lost = int(tiebreaks_parts[1])
                        except (ValueError, IndexError):
                            pass
                    
                    # Parser l'année avec validation
                    year_value = self._parse_numeric_value(cells[0].text)
                    if year_value is None or year_value < 1900 or year_value > 2100:
                        logger.warning(f"Année invalide trouvée: {cells[0].text}, ignorée")
                        continue
                    
                    stat_data = {
                        'player_id': player_id,
                        'year': int(year_value),  # Convertir en int et s'assurer que c'est valide
                        'matches_played': self._parse_numeric_value(cells[1].text),
                        'wins': self._parse_numeric_value(cells[2].text),
                        'losses': self._parse_numeric_value(cells[3].text),
                        'win_percentage': self._parse_numeric_value(cells[4].text),
                        'sets_won': sets_won,
                        'sets_lost': sets_lost,
                        'set_percentage': self._parse_numeric_value(cells[6].text),
                        'games_won': games_won,
                        'games_lost': games_lost,
                        'game_percentage': self._parse_numeric_value(cells[8].text),
                        'tiebreaks_won': tiebreaks_won,
                        'tiebreaks_lost': tiebreaks_lost,
                        'tiebreak_percentage': self._parse_numeric_value(cells[10].text),
                        'hold_percentage': self._parse_numeric_value(cells[12].text),
                        'break_percentage': self._parse_numeric_value(cells[13].text),
                        'ace_percentage': self._parse_numeric_value(cells[14].text),
                        'double_fault_percentage': self._parse_numeric_value(cells[15].text),
                        'first_serve_percentage': self._parse_numeric_value(cells[16].text),
                        'second_serve_percentage': self._parse_numeric_value(cells[17].text),
                        'service_points_won': self._parse_numeric_value(cells[18].text),
                        'return_points_won': self._parse_numeric_value(cells[19].text),
                        'total_points_won': self._parse_numeric_value(cells[20].text),
                        'dominance_ratio': self._parse_numeric_value(cells[21].text)
                    }
                    
                    stats.append(stat_data)
                    
                except Exception as e:
                    logger.error(f"Erreur lors du parsing des stats saisonnières: {e}")
                    continue
            
        except Exception as e:
            logger.error(f"Erreur lors du scraping des stats saisonnières: {e}")
        
        return stats
    
    def _scrape_surface_stats_selenium(self, driver, player_id: int) -> List[Dict]:
        """Scrape les statistiques par surface avec Selenium"""
        stats = []
        
        try:
            from selenium.webdriver.common.by import By
            from selenium.common.exceptions import NoSuchElementException
            
            # Chercher la table des stats par surface avec des sélecteurs plus précis
            table_selectors = [
                "//table[.//th[contains(text(), 'Split') and contains(text(), 'M') and contains(text(), 'W') and contains(text(), 'L')]]",
                "//table[.//th[contains(text(), 'Split')]]",
                "//table[.//th[contains(text(), 'Surface')]]",
                "//table[.//th[contains(text(), 'Hard') or contains(text(), 'Clay') or contains(text(), 'Grass')]]",
                "table[class*='surface']",
                "table[class*='court']"
            ]
            
            stats_table = None
            for selector in table_selectors:
                try:
                    if selector.startswith("//"):
                        stats_table = driver.find_element(By.XPATH, selector)
                    else:
                        stats_table = driver.find_element(By.CSS_SELECTOR, selector)
                    logger.debug(f"Table des stats de surface trouvée avec: {selector}")
                    break
                except NoSuchElementException:
                    continue
            
            if not stats_table:
                logger.warning("Aucune table des stats de surface trouvée")
                return stats
            
            # Récupérer les lignes de données
            rows = stats_table.find_elements(By.TAG_NAME, "tr")
            
            for row in rows[1:]:  # Ignorer l'en-tête
                try:
                    cells = row.find_elements(By.TAG_NAME, "td")
                    if len(cells) < 7:  # Au moins 7 colonnes pour les stats complètes
                        continue
                    
                    # Vérifier que c'est bien une ligne de stats de surface (pas une ligne vide ou autre)
                    surface_text = cells[0].text.strip()
                    if not surface_text or surface_text in ['', 'Split', 'Surface']:
                        continue
                    
                    # Vérifier que c'est bien une surface valide (Hard, Clay, Grass, etc.)
                    valid_surfaces = ['Hard', 'Clay', 'Grass', 'Carpet', 'Indoor']
                    if surface_text not in valid_surfaces and not any(surface in surface_text for surface in valid_surfaces):
                        continue
                    
                    # Parser les sets (format: "1687-488")
                    sets_text = cells[5].text.strip() if len(cells) > 5 else ""
                    sets_won = None
                    sets_lost = None
                    if '-' in sets_text:
                        try:
                            sets_parts = sets_text.split('-')
                            sets_won = int(sets_parts[0])
                            sets_lost = int(sets_parts[1])
                        except (ValueError, IndexError):
                            pass
                    
                    stat_data = {
                        'player_id': player_id,
                        'surface': surface_text,
                        'matches_played': self._parse_numeric_value(cells[1].text),
                        'wins': self._parse_numeric_value(cells[2].text),
                        'losses': self._parse_numeric_value(cells[3].text),
                        'win_percentage': self._parse_numeric_value(cells[4].text),
                        'sets_won': sets_won,
                        'sets_lost': sets_lost,
                        'set_percentage': self._parse_numeric_value(cells[6].text) if len(cells) > 6 else None
                    }
                    
                    # Vérifier que les données sont valides avant d'ajouter
                    if stat_data['surface'] and stat_data['matches_played'] is not None:
                        stats.append(stat_data)
                    
                except Exception as e:
                    logger.error(f"Erreur lors du parsing des stats de surface: {e}")
                    continue
            
        except Exception as e:
            logger.error(f"Erreur lors du scraping des stats de surface: {e}")
        
        return stats
    
    def _scrape_head_to_head_selenium(self, driver, player_id: int) -> List[Dict]:
        """Scrape les statistiques head-to-head avec Selenium"""
        h2h_stats = []
        
        try:
            from selenium.webdriver.common.by import By
            from selenium.common.exceptions import NoSuchElementException
            
            # Chercher la table des head-to-head
            table_selectors = [
                "table[class*='h2h']",
                "table[class*='head']",
                "table[class*='opponent']",
                "//table[.//th[contains(text(), 'Opponent') or contains(text(), 'H2H')]]",
                "//table[.//th[contains(text(), 'Meetings') or contains(text(), 'Wins')]]"
            ]
            
            h2h_table = None
            for selector in table_selectors:
                try:
                    if selector.startswith("//"):
                        h2h_table = driver.find_element(By.XPATH, selector)
                    else:
                        h2h_table = driver.find_element(By.CSS_SELECTOR, selector)
                    logger.debug(f"Table des H2H trouvée avec: {selector}")
                    break
                except NoSuchElementException:
                    continue
            
            if not h2h_table:
                logger.warning("Aucune table des H2H trouvée")
                return h2h_stats
            
            # Récupérer les lignes de données
            rows = h2h_table.find_elements(By.TAG_NAME, "tr")
            
            for row in rows[1:]:  # Ignorer l'en-tête
                try:
                    cells = row.find_elements(By.TAG_NAME, "td")
                    if len(cells) < 10:
                        continue
                    
                    # Parser les tiebreaks (format: "19" pour total, "9" pour gagnés, "10" pour perdus)
                    tiebreaks_played = self._parse_numeric_value(cells[5].text)
                    tiebreaks_won = self._parse_numeric_value(cells[6].text)
                    tiebreaks_lost = self._parse_numeric_value(cells[7].text)
                    
                    h2h_data = {
                        'player_id': player_id,
                        'opponent_name': cells[1].text.strip(),  # Colonne 1, pas 0
                        'meetings': self._parse_numeric_value(cells[0].text),  # Colonne 0
                        'wins': self._parse_numeric_value(cells[2].text),
                        'losses': self._parse_numeric_value(cells[3].text),
                        'win_percentage': self._parse_numeric_value(cells[4].text),
                        'tiebreaks_played': tiebreaks_played,
                        'tiebreaks_won': tiebreaks_won,
                        'tiebreaks_lost': tiebreaks_lost,
                        'tiebreak_percentage': self._parse_numeric_value(cells[8].text),
                        'first_meeting': self._parse_date_selenium(cells[9].text),
                        'last_meeting': self._parse_date_selenium(cells[10].text),
                        'dominance_ratio': self._parse_numeric_value(cells[12].text),
                        'ace_percentage': self._parse_numeric_value(cells[13].text),
                        'double_fault_percentage': self._parse_numeric_value(cells[14].text),
                        'first_serve_in': self._parse_numeric_value(cells[15].text),
                        'first_serve_percentage': self._parse_numeric_value(cells[16].text),
                        'second_serve_percentage': self._parse_numeric_value(cells[17].text),
                        'service_points_won': self._parse_numeric_value(cells[18].text),
                        'return_points_won': self._parse_numeric_value(cells[19].text),
                        'break_points_saved_percentage': self._parse_numeric_value(cells[20].text),
                        'break_points_converted_percentage': self._parse_numeric_value(cells[21].text)
                    }
                    
                    h2h_stats.append(h2h_data)
                    
                except Exception as e:
                    logger.error(f"Erreur lors du parsing des H2H: {e}")
                    continue
            
        except Exception as e:
            logger.error(f"Erreur lors du scraping des H2H: {e}")
        
        return h2h_stats
    
    def _parse_date_selenium(self, date_str: str) -> Optional[date]:
        """Parse une date depuis une chaîne (version Selenium)"""
        if not date_str or date_str.strip() == '':
            return None
            
        date_str = date_str.strip()
        
        try:
            # Gérer le cas où on a seulement une année (ex: "2023")
            if re.match(r'^\d{4}$', date_str):
                year = int(date_str)
                # Retourner le 1er janvier de cette année
                return date(year, 1, 1)
            
            # Gérer le cas où on a "YYYY-MM" (ex: "2023-05")
            if re.match(r'^\d{4}-\d{1,2}$', date_str):
                year, month = map(int, date_str.split('-'))
                # Retourner le 1er jour du mois
                return date(year, month, 1)
            
            # Formats de date courants
            date_formats = [
                '%Y-%m-%d',      # 2025-05-07
                '%m/%d/%Y',      # 05/07/2025
                '%d/%m/%Y',      # 07/05/2025
                '%Y/%m/%d',      # 2025/05/07
                '%d-%b-%Y',      # 07-May-2025
                '%d %b %Y',      # 07 May 2025
                '%b %d, %Y',     # May 07, 2025
                '%d-%B-%Y',      # 07-May-2025 (avec nom complet)
                '%d %B %Y',      # 07 May 2025 (avec nom complet)
                '%Y',            # 2025 (fallback)
                '%Y-%m'          # 2025-05 (fallback)
            ]
            
            for fmt in date_formats:
                try:
                    parsed_date = datetime.strptime(date_str, fmt).date()
                    logger.debug(f"Date parsée avec succès: {date_str} -> {parsed_date}")
                    return parsed_date
                except ValueError:
                    continue
            
            logger.warning(f"Format de date non reconnu: {date_str}")
            return None
            
        except Exception as e:
            logger.error(f"Erreur lors du parsing de la date {date_str}: {e}")
            return None
    
    def save_player_data(self, player_data: Dict) -> bool:
        """Sauvegarde les données d'un joueur en base"""
        try:
            # Vérifier si le joueur existe déjà
            existing_player = self.db_manager.get_player_by_url(player_data['player_url'])
            
            if existing_player:
                # Mettre à jour le joueur existant
                success = self.db_manager.update_player(existing_player['id'], player_data)
                player_id = existing_player['id']
            else:
                # Insérer un nouveau joueur
                player_id = self.db_manager.insert_player(player_data)
                success = player_id > 0
            
            if not success:
                logger.error(f"Échec de la sauvegarde du joueur {player_data['full_name']}")
                return False
            
            # Sauvegarder les matchs
            for match in player_data.get('recent_matches', []):
                match['player_id'] = player_id
                # Vérifier si le match existe déjà avec les paramètres requis
                if not self.db_manager.match_exists(
                    player_id=match['player_id'],
                    opponent_name=match['opponent_name'],
                    match_date=match['match_date'],
                    tournament=match['tournament'],
                    surface=match['surface'],
                    round=match['round']
                ):
                    self.db_manager.insert_match(match)
                    self.stats['matches_scraped'] += 1
            
            # Sauvegarder les statistiques saisonnières
            for stats in player_data.get('season_stats', []):
                stats['player_id'] = player_id
                self.db_manager.upsert_season_stats(stats)
            
            # Sauvegarder les statistiques de surface
            for stats in player_data.get('surface_stats', []):
                stats['player_id'] = player_id
                self.db_manager.upsert_surface_stats(stats)
            
            # Sauvegarder les head-to-head
            for h2h in player_data.get('head_to_head', []):
                h2h['player_id'] = player_id
                self.db_manager.upsert_head_to_head(h2h)
            
            self.stats['players_scraped'] += 1
            self.stats['database_operations'] += 1
            
            return True
            
        except Exception as e:
            logger.error(f"Erreur lors de la sauvegarde des données: {e}")
            self.email_alerter.alert_database_error("Save Player Data", str(e))
            return False
    
    def scrape_player_details_differential(self, player_data: Dict, update_since: str = None) -> Dict:
        """Scrape les détails d'un joueur en mode différentiel (seulement les nouvelles données)"""
        try:
            # Récupérer les données existantes
            existing_player = self.db_manager.get_player_by_url(player_data['player_url'])
            if not existing_player:
                logger.warning(f"Joueur {player_data['full_name']} non trouvé en base, utilisation du mode complet")
                return self.scrape_player_details(player_data)
            
            player_id = existing_player['id']
            
            # Initialiser avec les données de base du joueur
            detailed_player = player_data.copy()
            detailed_player['recent_matches'] = []
            detailed_player['season_stats'] = []
            detailed_player['surface_stats'] = []
            detailed_player['head_to_head'] = []
            
            # Utiliser Selenium pour les données dynamiques
            driver = self._init_selenium_driver()
            if driver:
                try:
                    # Naviguer vers la page du joueur
                    driver.get(player_data['player_url'])
                    time.sleep(self.scraping_config.get('page_load_delay', 3))
                    
                    # Extraire les informations de base (mise à jour)
                    self._extract_basic_info_selenium(driver, detailed_player)
                    
                    # Récupérer seulement les nouveaux matchs
                    if update_since:
                        existing_matches = self.db_manager.get_matches_since(player_id, update_since)
                        existing_match_keys = set()
                        for match in existing_matches:
                            key = f"{match['opponent_name']}_{match['match_date']}_{match['tournament']}"
                            existing_match_keys.add(key)
                        
                        new_matches = self._scrape_recent_matches_selenium(driver, detailed_player)
                        for match in new_matches:
                            key = f"{match['opponent_name']}_{match['match_date']}_{match['tournament']}"
                            if key not in existing_match_keys:
                                detailed_player['recent_matches'].append(match)
                    else:
                        # Si pas de date, récupérer tous les matchs récents
                        detailed_player['recent_matches'] = self._scrape_recent_matches_selenium(driver, detailed_player)
                    
                    # Récupérer les statistiques saisonnières (mise à jour)
                    detailed_player['season_stats'] = self._scrape_season_stats_selenium(driver, player_id)
                    
                    # Récupérer les statistiques de surface (mise à jour)
                    detailed_player['surface_stats'] = self._scrape_surface_stats_selenium(driver, player_id)
                    
                    # Récupérer les head-to-head (mise à jour)
                    detailed_player['head_to_head'] = self._scrape_head_to_head_selenium(driver, player_id)
                    
                except Exception as e:
                    logger.error(f"Erreur lors du scraping différentiel avec Selenium: {e}")
                    # Fallback vers le mode complet
                    return self.scrape_player_details(player_data)
                finally:
                    self._cleanup_selenium_driver()
            else:
                logger.warning("Selenium non disponible, utilisation du mode complet")
                return self.scrape_player_details(player_data)
            
            return detailed_player
            
        except Exception as e:
            logger.error(f"Erreur lors du scraping différentiel: {e}")
            return self.scrape_player_details(player_data)
    
    def save_player_data_differential(self, player_data: Dict) -> bool:
        """Sauvegarde les données d'un joueur en mode différentiel"""
        try:
            # Vérifier si le joueur existe déjà
            existing_player = self.db_manager.get_player_by_url(player_data['player_url'])
            
            if not existing_player:
                logger.warning(f"Joueur {player_data['full_name']} non trouvé, utilisation du mode complet")
                return self.save_player_data(player_data)
            
            player_id = existing_player['id']
            
            # Mettre à jour les informations de base du joueur
            success = self.db_manager.update_player(player_id, player_data)
            if not success:
                logger.error(f"Échec de la mise à jour du joueur {player_data['full_name']}")
                return False
            
            # Sauvegarder seulement les nouveaux matchs
            for match in player_data.get('recent_matches', []):
                match['player_id'] = player_id
                if not self.db_manager.match_exists(
                    player_id=match['player_id'],
                    opponent_name=match['opponent_name'],
                    match_date=match['match_date'],
                    tournament=match['tournament'],
                    surface=match['surface'],
                    round=match['round']
                ):
                    self.db_manager.insert_match(match)
                    self.stats['matches_scraped'] += 1
            
            # Mettre à jour les statistiques saisonnières (upsert)
            for stats in player_data.get('season_stats', []):
                stats['player_id'] = player_id
                self.db_manager.upsert_season_stats(stats)
            
            # Mettre à jour les statistiques de surface (upsert)
            for stats in player_data.get('surface_stats', []):
                stats['player_id'] = player_id
                self.db_manager.upsert_surface_stats(stats)
            
            # Mettre à jour les head-to-head (upsert)
            for h2h in player_data.get('head_to_head', []):
                h2h['player_id'] = player_id
                self.db_manager.upsert_head_to_head(h2h)
            
            self.stats['players_scraped'] += 1
            self.stats['database_operations'] += 1
            
            return True
            
        except Exception as e:
            logger.error(f"Erreur lors de la sauvegarde différentielle: {e}")
            self.email_alerter.alert_database_error("Save Player Data Differential", str(e))
            return False
    
    def run_full_scraping(self):
        """Exécute le scraping complet (ATP + WTA)"""
        logger.info("Début du scraping complet")
        
        start_time = time.time()
        
        try:
            # Scraper les joueurs ATP
            atp_players = self.scrape_players_list('M')
            logger.info(f"Scraping de {len(atp_players)} joueurs ATP terminé")
            
            # Scraper les joueurs WTA
            wta_players = self.scrape_players_list('F')
            logger.info(f"Scraping de {len(wta_players)} joueurs WTA terminé")
            
            # Combiner les listes
            all_players = atp_players + wta_players
            
            # Limiter le nombre de joueurs si configuré
            max_players = self.config.get('data', {}).get('max_players_per_gender', 1000)
            if len(all_players) > max_players * 2:
                all_players = all_players[:max_players * 2]
                logger.info(f"Limitation à {max_players * 2} joueurs")
            
            # Scraper les détails de chaque joueur
            for i, player in enumerate(all_players):
                try:
                    logger.info(f"Scraping des détails {i+1}/{len(all_players)}: {player['full_name']}")
                    
                    # Délai entre les requêtes
                    time.sleep(self.scraping_config.get('request_delay', 2))
                    
                    # Scraper les détails
                    detailed_player = self.scrape_player_details(player)
                    
                    # Sauvegarder en base
                    self.save_player_data(detailed_player)
                    
                except Exception as e:
                    logger.error(f"Erreur lors du scraping de {player['full_name']}: {e}")
                    continue
            
            # Afficher les statistiques finales
            duration = time.time() - start_time
            logger.info(f"Scraping terminé en {duration:.2f}s")
            logger.info(f"Statistiques: {self.stats}")
            
            # Vérifier les métriques
            self._check_metrics()
            
        except Exception as e:
            logger.error(f"Erreur lors du scraping complet: {e}")
            self.email_alerter.alert_scraping_failed("Full Scraping", str(e), 1)
    
    def _check_metrics(self):
        """Vérifie les métriques et envoie des alertes si nécessaire"""
        monitoring_config = self.config.get('monitoring', {})
        thresholds = monitoring_config.get('thresholds', {})
        
        # Vérifier le nombre minimum de joueurs
        min_players = thresholds.get('min_players_scraped', 100)
        if self.stats['players_scraped'] < min_players:
            self.email_alerter.alert_health_check_failed(
                'players_scraped', self.stats['players_scraped'], min_players
            )
        
        # Vérifier le taux d'erreur
        max_error_rate = thresholds.get('max_error_rate', 0.1)
        total_operations = self.stats['players_scraped'] + self.stats['matches_scraped']
        if total_operations > 0:
            error_rate = self.stats['errors_count'] / total_operations
            if error_rate > max_error_rate:
                self.email_alerter.alert_health_check_failed(
                    'error_rate', error_rate, max_error_rate
                )
        
        # Vérifier le temps de réponse
        max_response_time = thresholds.get('max_response_time', 10)
        if self.stats['response_time'] > max_response_time:
            self.email_alerter.alert_health_check_failed(
                'response_time', self.stats['response_time'], max_response_time
            )
    
    def cleanup(self):
        """Nettoie les ressources utilisées par le scraper"""
        try:
            if self.db_manager:
                self.db_manager.close()
            if self.session:
                self.session.close()
            
            # Nettoyer le driver Selenium
            self._cleanup_selenium_driver()
            
            # Vider le cache
            self.page_cache.clear()
            
            logger.info("Nettoyage des ressources terminé")
        except Exception as e:
            logger.error(f"Erreur lors du nettoyage: {e}") 