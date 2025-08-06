#!/usr/bin/env python3
"""
Script principal pour lancer le scraping de tennis
"""

import sys
import os
import logging
from datetime import datetime
import argparse

# Ajouter le répertoire courant au path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from scrapers.tennis_scraper import TennisScraper

def setup_logging(log_level: str = "INFO"):
    """Configure le système de logging"""
    # Créer le dossier logs s'il n'existe pas
    os.makedirs("logs", exist_ok=True)
    
    # Configuration du logging
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(f'logs/tennis_scraper_{datetime.now().strftime("%Y%m%d")}.log'),
            logging.StreamHandler(sys.stdout)
        ]
    )

def _get_players_for_full_scraping(scraper, args, logger):
    """Récupère la liste des joueurs pour le scraping complet"""
    all_players = []
    
    if args.gender in ['M', 'both']:
        logger.info("Scraping des joueurs ATP...")
        atp_players = scraper.scrape_players_list('M')
        logger.info(f"{len(atp_players)} joueurs ATP trouvés")
        
        if args.limit:
            atp_players = atp_players[:args.limit]
            logger.info(f"Limitation à {len(atp_players)} joueurs ATP")
        all_players.extend(atp_players)
    
    if args.gender in ['F', 'both']:
        logger.info("Scraping des joueurs WTA...")
        wta_players = scraper.scrape_players_list('F')
        logger.info(f"{len(wta_players)} joueurs WTA trouvés")
        
        if args.limit:
            wta_players = wta_players[:args.limit]
            logger.info(f"Limitation à {len(wta_players)} joueurs WTA")
        all_players.extend(wta_players)
    
    return all_players

def _get_players_for_differential_update(scraper, args, logger):
    """Récupère la liste des joueurs pour la mise à jour différentielle"""
    from datetime import datetime, timedelta
    
    # Si aucune date n'est spécifiée, utiliser la date d'il y a 7 jours
    if not args.update_since:
        update_since = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')
        logger.info(f"Aucune date spécifiée, utilisation de la date par défaut: {update_since}")
    else:
        update_since = args.update_since
        logger.info(f"Mise à jour depuis: {update_since}")
    
    # Récupérer les joueurs qui ont été mis à jour depuis la date spécifiée
    players_to_update = scraper.db_manager.get_players_updated_since(update_since)
    
    if not players_to_update:
        logger.info("Aucun joueur à mettre à jour")
        return []
    
    logger.info(f"{len(players_to_update)} joueurs à mettre à jour")
    return players_to_update

def _get_players_by_ids(scraper, args, logger):
    """Récupère les joueurs par leurs IDs"""
    if not args.player_ids:
        logger.error("Liste d'IDs de joueurs requise pour le mode update")
        return []
    
    try:
        player_ids = [int(pid.strip()) for pid in args.player_ids.split(',')]
        logger.info(f"Récupération de {len(player_ids)} joueurs par IDs")
        
        players = []
        for player_id in player_ids:
            player = scraper.db_manager.get_player_by_id(player_id)
            if player:
                players.append(player)
            else:
                logger.warning(f"Joueur avec ID {player_id} non trouvé")
        
        logger.info(f"{len(players)} joueurs trouvés")
        return players
        
    except ValueError as e:
        logger.error(f"Format d'IDs invalide: {e}")
        return []

def main():
    """Fonction principale"""
    parser = argparse.ArgumentParser(description='Scraper de tennis Tennis Abstract')
    parser.add_argument('--log-level', default='INFO', 
                       choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
                       help='Niveau de logging (défaut: INFO)')
    parser.add_argument('--test', action='store_true',
                       help='Lancer les tests de connectivité uniquement')
    parser.add_argument('--gender', choices=['M', 'F', 'both'], default='both',
                       help='Genre des joueurs à scraper (défaut: both)')
    parser.add_argument('--limit', type=int, default=None,
                       help='Limiter le nombre de joueurs à scraper')
    parser.add_argument('--mode', choices=['full', 'differential', 'update'], default='full',
                       help='Mode de scraping: full (complet), differential (mise à jour différentielle), update (mise à jour par IDs)')
    parser.add_argument('--player-ids', type=str, default=None,
                       help='Liste d\'IDs de joueurs séparés par des virgules (pour le mode update)')
    parser.add_argument('--update-since', type=str, default=None,
                       help='Date de dernière mise à jour (YYYY-MM-DD) pour le mode differential')
    
    args = parser.parse_args()
    
    # Configuration du logging
    setup_logging(args.log_level)
    logger = logging.getLogger(__name__)
    
    logger.info("Démarrage du scraper de tennis")
    logger.info(f"Configuration: log_level={args.log_level}, test={args.test}, gender={args.gender}")
    
    try:
        # Initialiser le scraper
        scraper = TennisScraper()
        logger.info("Scraper initialisé avec succès")
        
        if args.test:
            # Mode test - vérifier la connectivité
            logger.info("Mode test - vérification de la connectivité")
            
            # Test de la page ATP
            atp_url = scraper.urls_config.get('atp_players')
            if atp_url:
                response = scraper._make_request(atp_url)
                if response:
                    logger.info("Connectivité au site ATP OK")
                else:
                    logger.error("Impossible d'accéder au site ATP")
            
            # Test de la page WTA
            wta_url = scraper.urls_config.get('wta_players')
            if wta_url:
                response = scraper._make_request(wta_url)
                if response:
                    logger.info("Connectivité au site WTA OK")
                else:
                    logger.error("Impossible d'accéder au site WTA")
            
            logger.info("Tests de connectivité terminés")
            
        else:
            # Mode scraping selon le type demandé
            if args.mode == 'full':
                logger.info("Mode scraping complet")
                all_players = _get_players_for_full_scraping(scraper, args, logger)
                
            elif args.mode == 'differential':
                logger.info("Mode mise à jour différentielle")
                all_players = _get_players_for_differential_update(scraper, args, logger)
                
            elif args.mode == 'update':
                logger.info("Mode mise à jour par IDs")
                all_players = _get_players_by_ids(scraper, args, logger)
            
            if not all_players:
                logger.warning("Aucun joueur à traiter")
                return 0
            
            logger.info(f"Total: {len(all_players)} joueurs à traiter")
            
            # Traiter les joueurs selon le mode
            success_count = 0
            error_count = 0
            
            for i, player in enumerate(all_players):
                try:
                    logger.info(f"Traitement {i+1}/{len(all_players)}: {player['full_name']}")
                    
                    # Scraper les détails selon le mode
                    if args.mode == 'differential':
                        detailed_player = scraper.scrape_player_details_differential(player, args.update_since)
                    else:
                        detailed_player = scraper.scrape_player_details(player)
                    
                    # Sauvegarder en base selon le mode
                    if args.mode == 'differential':
                        success = scraper.save_player_data_differential(detailed_player)
                    else:
                        success = scraper.save_player_data(detailed_player)
                    
                    if success:
                        success_count += 1
                        logger.info(f"{player['full_name']} sauvegardé avec succès")
                    else:
                        error_count += 1
                        logger.error(f"Echec de la sauvegarde de {player['full_name']}")
                    
                except Exception as e:
                    error_count += 1
                    logger.error(f"Erreur lors du traitement de {player['full_name']}: {e}")
                    continue
            
            # Statistiques finales
            logger.info("Statistiques finales:")
            logger.info(f"   - Joueurs traités avec succès: {success_count}")
            logger.info(f"   - Erreurs: {error_count}")
            total_processed = success_count + error_count
            if total_processed > 0:
                logger.info(f"   - Taux de succès: {success_count/total_processed*100:.1f}%")
            else:
                logger.info("   - Aucun joueur traité")
            logger.info(f"   - Statistiques du scraper: {scraper.stats}")
        
        # Nettoyage
        scraper.cleanup()
        logger.info("Scraping terminé avec succès")
        
    except Exception as e:
        logger.error(f"Erreur fatale: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main()) 