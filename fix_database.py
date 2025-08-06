#!/usr/bin/env python3
"""
Script de correction pour la base de données tennis
Résout le problème des valeurs NULL dans la colonne year de season_stats
"""

import sys
import os
import logging
from datetime import datetime
import argparse

# Ajouter le répertoire courant au path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from utils.database_manager import DatabaseManager

def setup_logging(log_level: str = "INFO"):
    """Configure le système de logging"""
    os.makedirs("logs", exist_ok=True)
    
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(f'logs/fix_database_{datetime.now().strftime("%Y%m%d")}.log'),
            logging.StreamHandler(sys.stdout)
        ]
    )

def fix_null_year_values(db_manager: DatabaseManager) -> int:
    """Supprime les enregistrements season_stats avec year NULL"""
    try:
        # Compter les enregistrements avec year NULL
        count_query = "SELECT COUNT(*) FROM season_stats WHERE year IS NULL"
        result = db_manager.execute_query(count_query)
        null_count = result[0]['count'] if result else 0
        
        if null_count == 0:
            logging.info("Aucun enregistrement avec year NULL trouvé")
            return 0
        
        logging.info(f"Trouvé {null_count} enregistrements avec year NULL")
        
        # Supprimer les enregistrements avec year NULL
        delete_query = "DELETE FROM season_stats WHERE year IS NULL"
        deleted_count = db_manager.execute_update(delete_query)
        
        logging.info(f"Supprimé {deleted_count} enregistrements avec year NULL")
        return deleted_count
        
    except Exception as e:
        logging.error(f"Erreur lors de la correction des valeurs year NULL: {e}")
        return -1

def add_year_validation_constraint(db_manager: DatabaseManager) -> bool:
    """Ajoute une contrainte de validation pour s'assurer que year n'est jamais NULL"""
    try:
        # Vérifier si la contrainte existe déjà
        check_query = """
        SELECT constraint_name 
        FROM information_schema.table_constraints 
        WHERE table_name = 'season_stats' 
        AND constraint_name = 'season_stats_year_not_null'
        """
        result = db_manager.execute_query(check_query)
        
        if result:
            logging.info("Contrainte de validation year déjà présente")
            return True
        
        # Ajouter la contrainte
        constraint_query = """
        ALTER TABLE season_stats 
        ADD CONSTRAINT season_stats_year_not_null 
        CHECK (year IS NOT NULL AND year >= 1900 AND year <= 2100)
        """
        db_manager.execute_update(constraint_query)
        
        logging.info("Contrainte de validation year ajoutée avec succès")
        return True
        
    except Exception as e:
        logging.error(f"Erreur lors de l'ajout de la contrainte: {e}")
        return False

def main():
    """Fonction principale"""
    parser = argparse.ArgumentParser(description='Script de correction de la base de données tennis')
    parser.add_argument('--log-level', default='INFO', 
                       choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
                       help='Niveau de logging (défaut: INFO)')
    parser.add_argument('--fix-null-years', action='store_true',
                       help='Supprimer les enregistrements avec year NULL')
    parser.add_argument('--add-constraint', action='store_true',
                       help='Ajouter une contrainte de validation pour year')
    parser.add_argument('--all', action='store_true',
                       help='Exécuter toutes les corrections')
    
    args = parser.parse_args()
    
    # Configuration du logging
    setup_logging(args.log_level)
    logger = logging.getLogger(__name__)
    
    logger.info("Démarrage du script de correction de la base de données")
    
    try:
        # Initialiser le gestionnaire de base de données
        db_manager = DatabaseManager()
        logger.info("Connexion à la base de données établie")
        
        if args.fix_null_years or args.all:
            logger.info("Correction des valeurs year NULL...")
            deleted_count = fix_null_year_values(db_manager)
            if deleted_count >= 0:
                logger.info(f"Correction terminée: {deleted_count} enregistrements supprimés")
            else:
                logger.error("Échec de la correction des valeurs year NULL")
                return 1
        
        if args.add_constraint or args.all:
            logger.info("Ajout de la contrainte de validation year...")
            if add_year_validation_constraint(db_manager):
                logger.info("Contrainte de validation ajoutée avec succès")
            else:
                logger.error("Échec de l'ajout de la contrainte")
                return 1
        
        if not (args.fix_null_years or args.add_constraint or args.all):
            logger.info("Aucune action spécifiée. Utilisez --help pour voir les options disponibles")
        
        logger.info("Script de correction terminé avec succès")
        return 0
        
    except Exception as e:
        logger.error(f"Erreur fatale: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main()) 