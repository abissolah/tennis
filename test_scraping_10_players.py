#!/usr/bin/env python3
"""
Script de test pour scraper 10 joueurs avec mesures de performance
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

def main():
    """Fonction principale du test"""
    setup_logging()
    logger = logging.getLogger(__name__)
    
    # Liste de 10 joueurs populaires pour le test
    test_players = [
        {
            'name': 'Novak Djokovic',
            'url': 'https://www.tennisabstract.com/cgi-bin/player.cgi?p=NovakDjokovic',
            'gender': 'M'
        },
        {
            'name': 'Carlos Alcaraz',
            'url': 'https://www.tennisabstract.com/cgi-bin/player.cgi?p=CarlosAlcaraz',
            'gender': 'M'
        },
        {
            'name': 'Daniil Medvedev',
            'url': 'https://www.tennisabstract.com/cgi-bin/player.cgi?p=DaniilMedvedev',
            'gender': 'M'
        },
        {
            'name': 'Jannik Sinner',
            'url': 'https://www.tennisabstract.com/cgi-bin/player.cgi?p=JannikSinner',
            'gender': 'M'
        },
        {
            'name': 'Stefanos Tsitsipas',
            'url': 'https://www.tennisabstract.com/cgi-bin/player.cgi?p=StefanosTsitsipas',
            'gender': 'M'
        },
        {
            'name': 'Iga Swiatek',
            'url': 'https://www.tennisabstract.com/cgi-bin/player.cgi?p=IgaSwiatek',
            'gender': 'F'
        },
        {
            'name': 'Aryna Sabalenka',
            'url': 'https://www.tennisabstract.com/cgi-bin/player.cgi?p=ArynaSabalenka',
            'gender': 'F'
        },
        {
            'name': 'Coco Gauff',
            'url': 'https://www.tennisabstract.com/cgi-bin/player.cgi?p=CocoGauff',
            'gender': 'F'
        },
        {
            'name': 'Elena Rybakina',
            'url': 'https://www.tennisabstract.com/cgi-bin/player.cgi?p=ElenaRybakina',
            'gender': 'F'
        },
        {
            'name': 'Jessica Pegula',
            'url': 'https://www.tennisabstract.com/cgi-bin/player.cgi?p=JessicaPegula',
            'gender': 'F'
        }
    ]
    
    logger.info("=== DÉBUT DU TEST DE SCRAPING SUR 10 JOUEURS ===")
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
        
        logger.info(f"\n--- JOUEUR {i}/10: {player_name} ---")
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
            
            # Sauvegarder en base
            detailed_player = {
                **player_data,
                'basic_info': basic_info,
                'recent_matches': recent_matches,
                'season_stats': season_stats,
                'surface_stats': surface_stats,
                'head_to_head': head_to_head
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