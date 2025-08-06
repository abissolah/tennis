#!/usr/bin/env python3
"""
Script de test pour scraper 2 joueurs avec validation des données
"""

import sys
import os
import time
import logging
from datetime import datetime

# Ajouter le répertoire courant au path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from scrapers.tennis_scraper import TennisScraper

def setup_logging():
    """Configure le logging pour le test"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )

def validate_percentage(value):
    """Valide et corrige les pourcentages pour qu'ils soient entre 0 et 100"""
    if value is None:
        return None
    try:
        float_val = float(value)
        if float_val < 0:
            return 0.0
        elif float_val > 100:
            return 100.0
        return float_val
    except (ValueError, TypeError):
        return None

def validate_season_stats(stats_list):
    """Valide et corrige les statistiques de saison"""
    if not stats_list:
        return stats_list
    
    validated_stats = []
    for stats in stats_list:
        validated_stat = stats.copy()
        
        # Valider le champ year (obligatoire)
        if 'year' not in validated_stat or validated_stat['year'] is None:
            print(f"Champ 'year' manquant ou NULL, utilisation de l'année courante")
            validated_stat['year'] = datetime.now().year
        
        # Valider tous les pourcentages
        percentage_fields = [
            'win_percentage', 'set_percentage', 'game_percentage', 
            'tiebreak_percentage', 'hold_percentage', 'break_percentage',
            'ace_percentage', 'double_fault_percentage', 'first_serve_percentage',
            'second_serve_percentage', 'service_points_won', 'return_points_won',
            'total_points_won', 'dominance_ratio'
        ]
        
        for field in percentage_fields:
            if field in validated_stat:
                validated_stat[field] = validate_percentage(validated_stat[field])
        
        validated_stats.append(validated_stat)
    
    return validated_stats

def validate_surface_stats(stats_list):
    """Valide et corrige les statistiques par surface"""
    if not stats_list:
        return stats_list
    
    validated_stats = []
    for stats in stats_list:
        validated_stat = stats.copy()
        
        # Valider les pourcentages
        percentage_fields = ['win_percentage', 'set_percentage']
        
        for field in percentage_fields:
            if field in validated_stat:
                validated_stat[field] = validate_percentage(validated_stat[field])
        
        validated_stats.append(validated_stat)
    
    return validated_stats

def validate_head_to_head(h2h_list):
    """Valide et corrige les head-to-head"""
    if not h2h_list:
        return h2h_list
    
    validated_h2h = []
    for h2h in h2h_list:
        validated_item = h2h.copy()
        
        # Valider les pourcentages
        percentage_fields = [
            'win_percentage', 'tiebreak_percentage', 'ace_percentage',
            'double_fault_percentage', 'first_serve_in', 'first_serve_percentage',
            'second_serve_percentage', 'service_points_won', 'return_points_won',
            'break_points_saved_percentage', 'break_points_converted_percentage'
        ]
        
        for field in percentage_fields:
            if field in validated_item:
                validated_item[field] = validate_percentage(validated_item[field])
        
        validated_h2h.append(validated_item)
    
    return validated_h2h

def main():
    """Fonction principale du test"""
    setup_logging()
    logger = logging.getLogger(__name__)
    
    # Liste de 2 joueurs pour le test
    test_players = [
        {
            'name': 'Novak Djokovic',
            'url': 'https://www.tennisabstract.com/cgi-bin/player.cgi?p=NovakDjokovic',
            'gender': 'M'
        },
        {
            'name': 'Iga Swiatek',
            'url': 'https://www.tennisabstract.com/cgi-bin/player.cgi?p=IgaSwiatek',
            'gender': 'F'
        }
    ]
    
    logger.info("=== DÉBUT DU TEST DE SCRAPING SUR 2 JOUEURS ===")
    logger.info(f"Date et heure: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Initialiser le scraper
    scraper = TennisScraper()
    logger.info("Scraper initialisé avec succès")
    
    # Statistiques globales
    total_start_time = time.time()
    success_count = 0
    error_count = 0
    total_navigation_time = 0
    total_scraping_time = 0
    
    # Traiter chaque joueur
    for i, player_info in enumerate(test_players, 1):
        player_name = player_info['name']
        player_url = player_info['url']
        player_gender = player_info['gender']
        
        logger.info(f"\n--- JOUEUR {i}/2: {player_name} ---")
        logger.info(f"URL: {player_url}")
        
        player_start_time = time.time()
        
        try:
            # Extraire le prénom et le nom de famille
            name_parts = player_name.split(' ', 1)
            first_name = name_parts[0] if len(name_parts) > 0 else player_name
            last_name = name_parts[1] if len(name_parts) > 1 else ''
            
            # Créer un objet player pour le scraper
            player = {
                'first_name': first_name,
                'last_name': last_name,
                'full_name': player_name,
                'gender': player_gender,
                'player_url': player_url
            }
            
            # Mesurer le temps de navigation
            nav_start = time.time()
            logger.info(f"Navigation vers {player_url}...")
            
            # Utiliser la méthode Selenium directement
            if not scraper.driver_initialized:
                scraper._init_selenium_driver()
            
            scraper.driver.get(player_url)
            scraper.driver.implicitly_wait(1)
            
            nav_time = time.time() - nav_start
            total_navigation_time += nav_time
            logger.info(f"Navigation: {nav_time:.2f}s")
            
            # Mesurer le temps de scraping
            scrape_start = time.time()
            
            # Initialiser les données du joueur
            player_data = {
                'first_name': first_name,
                'last_name': last_name,
                'full_name': player_name,
                'gender': player_gender,
                'player_url': player_url
            }
            
            # Scraper les informations de base
            basic_info = scraper._extract_basic_info_selenium(scraper.driver, player_data)
            logger.info(f"Infos de base: {len(basic_info) if basic_info else 0} éléments")
            
            # Scraper les matchs récents
            recent_matches = scraper._scrape_recent_matches_selenium(scraper.driver, player_data)
            logger.info(f"Matchs récents: {len(recent_matches) if recent_matches else 0} éléments")
            
            # Scraper les stats de saison
            season_stats = scraper._scrape_season_stats_selenium(scraper.driver, 1)  # player_id temporaire
            logger.info(f"Stats de saison: {len(season_stats) if season_stats else 0} éléments")
            
            # Scraper les stats par surface
            surface_stats = scraper._scrape_surface_stats_selenium(scraper.driver, 1)  # player_id temporaire
            logger.info(f"Stats par surface: {len(surface_stats) if surface_stats else 0} éléments")
            
            # Scraper le head-to-head
            head_to_head = scraper._scrape_head_to_head_selenium(scraper.driver, 1)  # player_id temporaire
            logger.info(f"Head-to-head: {len(head_to_head) if head_to_head else 0} éléments")
            
            scrape_time = time.time() - scrape_start
            total_scraping_time += scrape_time
            logger.info(f"Scraping: {scrape_time:.2f}s")
            
            # Temps total pour ce joueur
            player_total_time = time.time() - player_start_time
            logger.info(f"Temps total pour {player_name}: {player_total_time:.2f}s")
            
            # Valider les données avant sauvegarde
            logger.info("Validation des données...")
            validated_season_stats = validate_season_stats(season_stats)
            validated_surface_stats = validate_surface_stats(surface_stats)
            validated_head_to_head = validate_head_to_head(head_to_head)
            
            logger.info(f"Stats de saison validées: {len(validated_season_stats)} éléments")
            logger.info(f"Stats par surface validées: {len(validated_surface_stats)} éléments")
            logger.info(f"Head-to-head validés: {len(validated_head_to_head)} éléments")
            
            # Sauvegarder en base
            detailed_player = {
                **player_data,
                'basic_info': basic_info,
                'recent_matches': recent_matches,
                'season_stats': validated_season_stats,
                'surface_stats': validated_surface_stats,
                'head_to_head': validated_head_to_head
            }
            
            if scraper.save_player_data(detailed_player):
                success_count += 1
                logger.info(f"✅ {player_name} sauvegardé avec succès")
            else:
                error_count += 1
                logger.error(f"❌ Échec de la sauvegarde de {player_name}")
            
        except Exception as e:
            error_count += 1
            player_total_time = time.time() - player_start_time
            logger.error(f"❌ Erreur lors du traitement de {player_name}: {e}")
            logger.error(f"Temps écoulé: {player_total_time:.2f}s")
            
            # Attendre un peu avant de continuer en cas d'erreur de connexion
            if "ConnectionResetError" in str(e) or "WinError 10054" in str(e):
                logger.info("Erreur de connexion détectée, attente de 5 secondes...")
                time.sleep(5)
            
            continue
    
    # Statistiques finales
    total_time = time.time() - total_start_time
    
    logger.info(f"\n=== STATISTIQUES FINALES ===")
    logger.info(f"Temps total: {total_time:.2f}s")
    logger.info(f"Temps moyen par joueur: {total_time/len(test_players):.2f}s")
    logger.info(f"Temps total de navigation: {total_navigation_time:.2f}s")
    logger.info(f"Temps total de scraping: {total_scraping_time:.2f}s")
    logger.info(f"Joueurs traités avec succès: {success_count}")
    logger.info(f"Erreurs: {error_count}")
    logger.info(f"Taux de succès: {success_count/len(test_players)*100:.1f}%")
    
    # Nettoyage
    scraper.cleanup()
    logger.info("Test terminé avec succès")
    
    return 0

if __name__ == "__main__":
    sys.exit(main()) 