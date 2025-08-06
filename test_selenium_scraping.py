#!/usr/bin/env python3
"""
Script de test pour vérifier le scraping Selenium des détails des joueurs
"""

import sys
import os
import logging
from datetime import datetime

# Ajouter le répertoire parent au path pour importer les modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from scrapers.tennis_scraper import TennisScraper

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'logs/test_selenium_{datetime.now().strftime("%Y%m%d")}.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

def test_player_details_scraping():
    """Test le scraping des détails d'un joueur spécifique"""
    
    # Créer une instance du scraper
    scraper = TennisScraper()
    
    try:
        # Test avec un joueur ATP connu (Djokovic)
        test_player = {
            'first_name': 'Novak',
            'last_name': 'Djokovic',
            'full_name': 'Novak Djokovic',
            'player_url': 'https://tennisabstract.com/cgi-bin/player.cgi?p=NovakDjokovic',
            'gender': 'M',
            'age': 36,
            'elo_rating': 2000,
            'atp_rank': 1,
            'log_diff': 0.5
        }
        
        logger.info(f"Début du test avec {test_player['full_name']}")
        logger.info(f"URL: {test_player['player_url']}")
        
        # Scraper les détails du joueur
        detailed_player = scraper.scrape_player_details(test_player)
        
        # Afficher les résultats
        logger.info("=== RÉSULTATS DU SCRAPING ===")
        logger.info(f"Joueur: {detailed_player['full_name']}")
        logger.info(f"Main dominante: {detailed_player.get('plays', 'Non trouvé')}")
        logger.info(f"Entraîneur: {detailed_player.get('coached_by', 'Non trouvé')}")
        
        # Statistiques des matchs
        matches = detailed_player.get('recent_matches', [])
        logger.info(f"Matchs récents récupérés: {len(matches)}")
        if matches:
            logger.info(f"Premier match: {matches[0]}")
        
        # Statistiques saisonnières
        season_stats = detailed_player.get('season_stats', [])
        logger.info(f"Stats saisonnières récupérées: {len(season_stats)}")
        if season_stats:
            logger.info(f"Première stat saisonnière: {season_stats[0]}")
        
        # Statistiques par surface
        surface_stats = detailed_player.get('surface_stats', [])
        logger.info(f"Stats par surface récupérées: {len(surface_stats)}")
        if surface_stats:
            logger.info(f"Première stat de surface: {surface_stats[0]}")
        
        # Head-to-head
        h2h_stats = detailed_player.get('head_to_head', [])
        logger.info(f"Head-to-head récupérés: {len(h2h_stats)}")
        if h2h_stats:
            logger.info(f"Premier H2H: {h2h_stats[0]}")
        
        # Vérifier si des données ont été récupérées
        total_data = len(matches) + len(season_stats) + len(surface_stats) + len(h2h_stats)
        if total_data > 0:
            logger.info(f"✅ SUCCÈS: {total_data} éléments de données récupérés")
        else:
            logger.warning("⚠️ ATTENTION: Aucune donnée récupérée")
        
        return detailed_player
        
    except Exception as e:
        logger.error(f"Erreur lors du test: {e}")
        return None
    
    finally:
        # Nettoyer les ressources
        scraper.cleanup()

def test_multiple_players():
    """Test avec plusieurs joueurs pour vérifier la robustesse"""
    
    scraper = TennisScraper()
    
    # Liste de joueurs de test
    test_players = [
        {
            'full_name': 'Novak Djokovic',
            'player_url': 'https://tennisabstract.com/cgi-bin/player.cgi?p=NovakDjokovic',
            'gender': 'M'
        },
        {
            'full_name': 'Carlos Alcaraz',
            'player_url': 'https://tennisabstract.com/cgi-bin/player.cgi?p=CarlosAlcaraz',
            'gender': 'M'
        },
        {
            'full_name': 'Iga Swiatek',
            'player_url': 'https://tennisabstract.com/cgi-bin/player.cgi?p=IgaSwiatek',
            'gender': 'F'
        }
    ]
    
    results = []
    
    try:
        for i, player in enumerate(test_players, 1):
            logger.info(f"\n=== TEST {i}/{len(test_players)}: {player['full_name']} ===")
            
            # Ajouter les champs manquants
            player.update({
                'first_name': player['full_name'].split()[0],
                'last_name': ' '.join(player['full_name'].split()[1:]),
                'age': 25,
                'elo_rating': 1800,
                'atp_rank': 10,
                'log_diff': 0.3
            })
            
            # Scraper les détails
            detailed_player = scraper.scrape_player_details(player)
            
            # Compter les données récupérées
            matches_count = len(detailed_player.get('recent_matches', []))
            season_count = len(detailed_player.get('season_stats', []))
            surface_count = len(detailed_player.get('surface_stats', []))
            h2h_count = len(detailed_player.get('head_to_head', []))
            
            total_data = matches_count + season_count + surface_count + h2h_count
            
            logger.info(f"Résultats pour {player['full_name']}:")
            logger.info(f"  - Matchs: {matches_count}")
            logger.info(f"  - Stats saisonnières: {season_count}")
            logger.info(f"  - Stats surface: {surface_count}")
            logger.info(f"  - H2H: {h2h_count}")
            logger.info(f"  - Total: {total_data}")
            
            results.append({
                'player': player['full_name'],
                'total_data': total_data,
                'matches': matches_count,
                'season_stats': season_count,
                'surface_stats': surface_count,
                'h2h': h2h_count
            })
            
            # Délai entre les tests
            import time
            time.sleep(2)
    
    except Exception as e:
        logger.error(f"Erreur lors du test multiple: {e}")
    
    finally:
        scraper.cleanup()
    
    # Résumé des résultats
    logger.info("\n=== RÉSUMÉ DES TESTS ===")
    for result in results:
        status = "✅" if result['total_data'] > 0 else "❌"
        logger.info(f"{status} {result['player']}: {result['total_data']} données")
    
    return results

if __name__ == "__main__":
    logger.info("Début des tests de scraping Selenium")
    
    # Test avec un seul joueur
    print("\n" + "="*50)
    print("TEST 1: Scraping d'un joueur spécifique")
    print("="*50)
    test_player_details_scraping()
    
    # Test avec plusieurs joueurs
    print("\n" + "="*50)
    print("TEST 2: Test avec plusieurs joueurs")
    print("="*50)
    test_multiple_players()
    
    logger.info("Tests terminés") 