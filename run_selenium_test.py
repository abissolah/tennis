#!/usr/bin/env python3
"""
Script de lancement pour tester le scraping Selenium optimisé
"""

import sys
import os
import logging
import time
from datetime import datetime

# Ajouter le répertoire parent au path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from scrapers.tennis_scraper import TennisScraper

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'logs/selenium_test_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

def main():
    """Fonction principale pour tester le scraping Selenium"""
    
    logger.info("🚀 Début du test de scraping Selenium optimisé")
    
    # Créer une instance du scraper
    scraper = TennisScraper()
    
    try:
        # Test avec un joueur ATP (Djokovic)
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
        
        logger.info(f"🎾 Test avec {test_player['full_name']}")
        logger.info(f"📄 URL: {test_player['player_url']}")
        
        # Mesurer le temps de scraping
        start_time = time.time()
        
        # Scraper les détails du joueur
        detailed_player = scraper.scrape_player_details(test_player)
        
        end_time = time.time()
        duration = end_time - start_time
        
        logger.info(f"⏱️ Temps de scraping: {duration:.2f} secondes")
        
        # Analyser les résultats
        matches = detailed_player.get('recent_matches', [])
        season_stats = detailed_player.get('season_stats', [])
        surface_stats = detailed_player.get('surface_stats', [])
        h2h_stats = detailed_player.get('head_to_head', [])
        
        total_data = len(matches) + len(season_stats) + len(surface_stats) + len(h2h_stats)
        
        logger.info("\n" + "="*60)
        logger.info("📊 RÉSULTATS DU SCRAPING")
        logger.info("="*60)
        logger.info(f"👤 Joueur: {detailed_player['full_name']}")
        logger.info(f"🤚 Main dominante: {detailed_player.get('plays', 'Non trouvé')}")
        logger.info(f"👨‍🏫 Entraîneur: {detailed_player.get('coached_by', 'Non trouvé')}")
        logger.info("")
        logger.info(f"🎯 Matchs récents: {len(matches)}")
        logger.info(f"📈 Stats saisonnières: {len(season_stats)}")
        logger.info(f"🏟️ Stats par surface: {len(surface_stats)}")
        logger.info(f"⚔️ Head-to-head: {len(h2h_stats)}")
        logger.info(f"📊 Total données: {total_data}")
        logger.info("")
        
        # Afficher quelques exemples de données
        if matches:
            logger.info("📋 Exemple de match récent:")
            match = matches[0]
            logger.info(f"   Date: {match.get('match_date')}")
            logger.info(f"   Tournoi: {match.get('tournament')}")
            logger.info(f"   Surface: {match.get('surface')}")
            logger.info(f"   Adversaire: {match.get('opponent_name')}")
            logger.info(f"   Résultat: {match.get('result')}")
            logger.info(f"   Score: {match.get('score')}")
        
        if season_stats:
            logger.info("📈 Exemple de stat saisonnière:")
            stat = season_stats[0]
            logger.info(f"   Année: {stat.get('year')}")
            logger.info(f"   Matchs: {stat.get('matches_played')}")
            logger.info(f"   Victoires: {stat.get('wins')}")
            logger.info(f"   Défaites: {stat.get('losses')}")
            logger.info(f"   % Victoires: {stat.get('win_percentage')}%")
        
        if surface_stats:
            logger.info("🏟️ Exemple de stat par surface:")
            stat = surface_stats[0]
            logger.info(f"   Surface: {stat.get('surface')}")
            logger.info(f"   Matchs: {stat.get('matches_played')}")
            logger.info(f"   Victoires: {stat.get('wins')}")
            logger.info(f"   Défaites: {stat.get('losses')}")
            logger.info(f"   % Victoires: {stat.get('win_percentage')}%")
        
        if h2h_stats:
            logger.info("⚔️ Exemple de head-to-head:")
            h2h = h2h_stats[0]
            logger.info(f"   Adversaire: {h2h.get('opponent_name')}")
            logger.info(f"   Rencontres: {h2h.get('meetings')}")
            logger.info(f"   Victoires: {h2h.get('wins')}")
            logger.info(f"   Défaites: {h2h.get('losses')}")
            logger.info(f"   % Victoires: {h2h.get('win_percentage')}%")
        
        # Évaluation finale
        logger.info("\n" + "="*60)
        if total_data > 0:
            logger.info("✅ SUCCÈS: Données récupérées avec succès!")
            logger.info(f"📈 Performance: {total_data} éléments en {duration:.2f}s")
            if duration < 30:
                logger.info("🚀 Performance excellente (< 30s)")
            elif duration < 60:
                logger.info("⚡ Performance bonne (< 60s)")
            else:
                logger.info("🐌 Performance lente (> 60s)")
        else:
            logger.error("❌ ÉCHEC: Aucune donnée récupérée")
        
        logger.info("="*60)
        
        return detailed_player
        
    except Exception as e:
        logger.error(f"❌ Erreur lors du test: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return None
    
    finally:
        # Nettoyer les ressources
        logger.info("🧹 Nettoyage des ressources...")
        scraper.cleanup()
        logger.info("✅ Nettoyage terminé")

if __name__ == "__main__":
    main() 