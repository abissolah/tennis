"""
Module de gestion de la base de données PostgreSQL pour le scraper de tennis
"""

import psycopg2
import psycopg2.extras
from psycopg2 import pool
import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, date
import yaml
from contextlib import contextmanager

logger = logging.getLogger(__name__)

class DatabaseManager:
    """Classe pour gérer les opérations de base de données"""
    
    def __init__(self, config_path: str = "config/config.yaml"):
        """Initialise le gestionnaire de base de données"""
        self.config = self._load_config(config_path)
        self.db_config = self.config.get('database', {})
        self.connection_pool = None
        self._initialize_pool()
        
    def _load_config(self, config_path: str) -> Dict:
        """Charge la configuration depuis le fichier YAML"""
        try:
            with open(config_path, 'r', encoding='utf-8') as file:
                return yaml.safe_load(file)
        except Exception as e:
            logger.error(f"Erreur lors du chargement de la configuration: {e}")
            return {}
    
    def _initialize_pool(self):
        """Initialise le pool de connexions"""
        try:
            self.connection_pool = psycopg2.pool.SimpleConnectionPool(
                minconn=1,
                maxconn=10,
                host=self.db_config.get('host', 'localhost'),
                port=self.db_config.get('port', 5432),
                database=self.db_config.get('name', 'tennis_stats'),
                user=self.db_config.get('user', 'postgres'),
                password=self.db_config.get('password', ''),
                options=f"-c search_path={self.db_config.get('schema', 'public')}"
            )
            logger.info("Pool de connexions PostgreSQL initialisé avec succès")
        except Exception as e:
            logger.error(f"Erreur lors de l'initialisation du pool de connexions: {e}")
            raise
    
    @contextmanager
    def get_connection(self):
        """Contexte manager pour obtenir une connexion du pool"""
        conn = None
        try:
            conn = self.connection_pool.getconn()
            yield conn
        except Exception as e:
            if conn:
                conn.rollback()
            logger.error(f"Erreur de base de données: {e}")
            raise
        finally:
            if conn:
                self.connection_pool.putconn(conn)
    
    def execute_query(self, query: str, params: tuple = None) -> List[Dict]:
        """Exécute une requête SELECT et retourne les résultats"""
        with self.get_connection() as conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
                cursor.execute(query, params)
                return cursor.fetchall()
    
    def execute_update(self, query: str, params: tuple = None) -> int:
        """Exécute une requête UPDATE/INSERT/DELETE et retourne le nombre de lignes affectées"""
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(query, params)
                conn.commit()
                return cursor.rowcount
    
    def execute_many(self, query: str, params_list: List[tuple]) -> int:
        """Exécute une requête avec plusieurs paramètres (batch insert/update)"""
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.executemany(query, params_list)
                conn.commit()
                return cursor.rowcount
    
    # Méthodes spécifiques pour les joueurs
    
    def insert_player(self, player_data: Dict) -> int:
        """Insère un nouveau joueur et retourne son ID"""
        query = """
        INSERT INTO players (first_name, last_name, full_name, player_url, gender, 
                           age, elo_rating, atp_rank, log_diff, plays, coached_by)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING id
        """
        
        params = (
            player_data.get('first_name'),
            player_data.get('last_name'),
            player_data.get('full_name'),
            player_data.get('player_url'),
            player_data.get('gender'),
            player_data.get('age'),
            player_data.get('elo_rating'),
            player_data.get('atp_rank'),
            player_data.get('log_diff'),
            player_data.get('plays'),
            player_data.get('coached_by')
        )
        
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(query, params)
                player_id = cursor.fetchone()[0]
                conn.commit()
                return player_id
    
    def update_player(self, player_id: int, player_data: Dict) -> bool:
        """Met à jour les informations d'un joueur"""
        query = """
        UPDATE players 
        SET first_name = %s, last_name = %s, full_name = %s, gender = %s,
            age = %s, elo_rating = %s, atp_rank = %s, log_diff = %s,
            plays = %s, coached_by = %s, updated_at = CURRENT_TIMESTAMP
        WHERE id = %s
        """
        
        params = (
            player_data.get('first_name'),
            player_data.get('last_name'),
            player_data.get('full_name'),
            player_data.get('gender'),
            player_data.get('age'),
            player_data.get('elo_rating'),
            player_data.get('atp_rank'),
            player_data.get('log_diff'),
            player_data.get('plays'),
            player_data.get('coached_by'),
            player_id
        )
        
        return self.execute_update(query, params) > 0
    
    def get_player_by_url(self, player_url: str) -> Optional[Dict]:
        """Récupère un joueur par son URL"""
        query = "SELECT * FROM players WHERE player_url = %s"
        results = self.execute_query(query, (player_url,))
        return results[0] if results else None
    
    def get_all_players(self, gender: str = None) -> List[Dict]:
        """Récupère tous les joueurs, optionnellement filtrés par genre"""
        if gender:
            query = "SELECT * FROM players WHERE gender = %s ORDER BY elo_rating DESC"
            return self.execute_query(query, (gender,))
        else:
            query = "SELECT * FROM players ORDER BY elo_rating DESC"
            return self.execute_query(query)
    
    def get_player_by_id(self, player_id: int) -> Optional[Dict]:
        """Récupère un joueur par son ID"""
        query = "SELECT * FROM players WHERE id = %s"
        results = self.execute_query(query, (player_id,))
        return results[0] if results else None
    
    def get_players_updated_since(self, update_since: str) -> List[Dict]:
        """Récupère les joueurs mis à jour depuis une date donnée"""
        query = """
        SELECT DISTINCT p.* FROM players p
        LEFT JOIN matches m ON p.id = m.player_id
        LEFT JOIN season_stats ss ON p.id = ss.player_id
        LEFT JOIN surface_stats sst ON p.id = sst.player_id
        LEFT JOIN head_to_head h2h ON p.id = h2h.player_id
        WHERE p.updated_at >= %s 
           OR m.created_at >= %s 
           OR ss.updated_at >= %s 
           OR sst.updated_at >= %s 
           OR h2h.updated_at >= %s
        ORDER BY p.elo_rating DESC
        """
        return self.execute_query(query, (update_since, update_since, update_since, update_since, update_since))
    
    def get_matches_since(self, player_id: int, since_date: str) -> List[Dict]:
        """Récupère les matchs d'un joueur depuis une date donnée"""
        query = """
        SELECT * FROM matches 
        WHERE player_id = %s AND match_date >= %s
        ORDER BY match_date DESC
        """
        return self.execute_query(query, (player_id, since_date))
    
    def get_latest_season_stats(self, player_id: int) -> List[Dict]:
        """Récupère les statistiques saisonnières les plus récentes d'un joueur"""
        query = """
        SELECT * FROM season_stats 
        WHERE player_id = %s
        ORDER BY year DESC
        """
        return self.execute_query(query, (player_id,))
    
    def get_latest_surface_stats(self, player_id: int) -> List[Dict]:
        """Récupère les statistiques de surface les plus récentes d'un joueur"""
        query = """
        SELECT * FROM surface_stats 
        WHERE player_id = %s
        ORDER BY updated_at DESC
        """
        return self.execute_query(query, (player_id,))
    
    def get_latest_head_to_head(self, player_id: int) -> List[Dict]:
        """Récupère les head-to-head les plus récents d'un joueur"""
        query = """
        SELECT * FROM head_to_head 
        WHERE player_id = %s
        ORDER BY updated_at DESC
        """
        return self.execute_query(query, (player_id,))
    
    # Méthodes pour les matchs
    
    def insert_match(self, match_data: Dict) -> int:
        """Insère un nouveau match"""
        query = """
        INSERT INTO matches (player_id, opponent_name, match_date, tournament, surface,
                           round, result, score, dominance_ratio, ace_ratio,
                           double_fault_ratio, first_serve_won_ratio, second_serve_won_ratio,
                           break_points_saved, match_time)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING id
        """
        
        params = (
            match_data.get('player_id'),
            match_data.get('opponent_name'),
            match_data.get('match_date'),
            match_data.get('tournament'),
            match_data.get('surface'),
            match_data.get('round'),
            match_data.get('result'),
            match_data.get('score'),
            match_data.get('dominance_ratio'),
            match_data.get('ace_ratio'),
            match_data.get('double_fault_ratio'),
            match_data.get('first_serve_won_ratio'),
            match_data.get('second_serve_won_ratio'),
            match_data.get('break_points_saved'),
            match_data.get('match_time')
        )
        
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(query, params)
                match_id = cursor.fetchone()[0]
                conn.commit()
                return match_id
    
    def match_exists(self, player_id: int, opponent_name: str, match_date: date, 
                    tournament: str, surface: str, round: str) -> bool:
        """Vérifie si un match existe déjà"""
        query = """
        SELECT COUNT(*) FROM matches 
        WHERE player_id = %s AND opponent_name = %s AND match_date = %s 
        AND tournament = %s AND surface = %s AND round = %s
        """
        
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(query, (player_id, opponent_name, match_date, 
                                     tournament, surface, round))
                count = cursor.fetchone()[0]
                return count > 0
    
    # Méthodes pour les statistiques saisonnières
    
    def upsert_season_stats(self, stats_data: Dict) -> bool:
        """Insère ou met à jour les statistiques saisonnières"""
        query = """
        INSERT INTO season_stats (player_id, year, matches_played, wins, losses,
                                win_percentage, sets_won, sets_lost, set_percentage,
                                games_won, games_lost, game_percentage, tiebreaks_won,
                                tiebreaks_lost, tiebreak_percentage, hold_percentage,
                                break_percentage, ace_percentage, double_fault_percentage,
                                first_serve_percentage, second_serve_percentage,
                                service_points_won, return_points_won, total_points_won,
                                dominance_ratio)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (player_id, year) 
        DO UPDATE SET
            matches_played = EXCLUDED.matches_played,
            wins = EXCLUDED.wins,
            losses = EXCLUDED.losses,
            win_percentage = EXCLUDED.win_percentage,
            sets_won = EXCLUDED.sets_won,
            sets_lost = EXCLUDED.sets_lost,
            set_percentage = EXCLUDED.set_percentage,
            games_won = EXCLUDED.games_won,
            games_lost = EXCLUDED.games_lost,
            game_percentage = EXCLUDED.game_percentage,
            tiebreaks_won = EXCLUDED.tiebreaks_won,
            tiebreaks_lost = EXCLUDED.tiebreaks_lost,
            tiebreak_percentage = EXCLUDED.tiebreak_percentage,
            hold_percentage = EXCLUDED.hold_percentage,
            break_percentage = EXCLUDED.break_percentage,
            ace_percentage = EXCLUDED.ace_percentage,
            double_fault_percentage = EXCLUDED.double_fault_percentage,
            first_serve_percentage = EXCLUDED.first_serve_percentage,
            second_serve_percentage = EXCLUDED.second_serve_percentage,
            service_points_won = EXCLUDED.service_points_won,
            return_points_won = EXCLUDED.return_points_won,
            total_points_won = EXCLUDED.total_points_won,
            dominance_ratio = EXCLUDED.dominance_ratio,
            updated_at = CURRENT_TIMESTAMP
        """
        
        params = (
            stats_data.get('player_id'),
            stats_data.get('year'),
            stats_data.get('matches_played'),
            stats_data.get('wins'),
            stats_data.get('losses'),
            stats_data.get('win_percentage'),
            stats_data.get('sets_won'),
            stats_data.get('sets_lost'),
            stats_data.get('set_percentage'),
            stats_data.get('games_won'),
            stats_data.get('games_lost'),
            stats_data.get('game_percentage'),
            stats_data.get('tiebreaks_won'),
            stats_data.get('tiebreaks_lost'),
            stats_data.get('tiebreak_percentage'),
            stats_data.get('hold_percentage'),
            stats_data.get('break_percentage'),
            stats_data.get('ace_percentage'),
            stats_data.get('double_fault_percentage'),
            stats_data.get('first_serve_percentage'),
            stats_data.get('second_serve_percentage'),
            stats_data.get('service_points_won'),
            stats_data.get('return_points_won'),
            stats_data.get('total_points_won'),
            stats_data.get('dominance_ratio')
        )
        
        return self.execute_update(query, params) > 0
    
    # Méthodes pour les statistiques de surface
    
    def upsert_surface_stats(self, stats_data: Dict) -> bool:
        """Insère ou met à jour les statistiques par surface"""
        query = """
        INSERT INTO surface_stats (player_id, surface, matches_played, wins, losses,
                                 win_percentage, sets_won, sets_lost, set_percentage)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (player_id, surface) 
        DO UPDATE SET
            matches_played = EXCLUDED.matches_played,
            wins = EXCLUDED.wins,
            losses = EXCLUDED.losses,
            win_percentage = EXCLUDED.win_percentage,
            sets_won = EXCLUDED.sets_won,
            sets_lost = EXCLUDED.sets_lost,
            set_percentage = EXCLUDED.set_percentage,
            updated_at = CURRENT_TIMESTAMP
        """
        
        params = (
            stats_data.get('player_id'),
            stats_data.get('surface'),
            stats_data.get('matches_played'),
            stats_data.get('wins'),
            stats_data.get('losses'),
            stats_data.get('win_percentage'),
            stats_data.get('sets_won'),
            stats_data.get('sets_lost'),
            stats_data.get('set_percentage')
        )
        
        return self.execute_update(query, params) > 0
    
    # Méthodes pour les head-to-head
    
    def upsert_head_to_head(self, h2h_data: Dict) -> bool:
        """Insère ou met à jour les statistiques head-to-head"""
        query = """
        INSERT INTO head_to_head (player_id, opponent_name, meetings, wins, losses,
                                win_percentage, tiebreaks_played, tiebreaks_won,
                                tiebreaks_lost, tiebreak_percentage, first_meeting,
                                last_meeting, dominance_ratio, ace_percentage,
                                double_fault_percentage, first_serve_in,
                                first_serve_percentage, second_serve_percentage,
                                service_points_won, return_points_won,
                                break_points_saved_percentage, break_points_converted_percentage)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (player_id, opponent_name) 
        DO UPDATE SET
            meetings = EXCLUDED.meetings,
            wins = EXCLUDED.wins,
            losses = EXCLUDED.losses,
            win_percentage = EXCLUDED.win_percentage,
            tiebreaks_played = EXCLUDED.tiebreaks_played,
            tiebreaks_won = EXCLUDED.tiebreaks_won,
            tiebreaks_lost = EXCLUDED.tiebreaks_lost,
            tiebreak_percentage = EXCLUDED.tiebreak_percentage,
            first_meeting = EXCLUDED.first_meeting,
            last_meeting = EXCLUDED.last_meeting,
            dominance_ratio = EXCLUDED.dominance_ratio,
            ace_percentage = EXCLUDED.ace_percentage,
            double_fault_percentage = EXCLUDED.double_fault_percentage,
            first_serve_in = EXCLUDED.first_serve_in,
            first_serve_percentage = EXCLUDED.first_serve_percentage,
            second_serve_percentage = EXCLUDED.second_serve_percentage,
            service_points_won = EXCLUDED.service_points_won,
            return_points_won = EXCLUDED.return_points_won,
            break_points_saved_percentage = EXCLUDED.break_points_saved_percentage,
            break_points_converted_percentage = EXCLUDED.break_points_converted_percentage,
            updated_at = CURRENT_TIMESTAMP
        """
        
        params = (
            h2h_data.get('player_id'),
            h2h_data.get('opponent_name'),
            h2h_data.get('meetings'),
            h2h_data.get('wins'),
            h2h_data.get('losses'),
            h2h_data.get('win_percentage'),
            h2h_data.get('tiebreaks_played'),
            h2h_data.get('tiebreaks_won'),
            h2h_data.get('tiebreaks_lost'),
            h2h_data.get('tiebreak_percentage'),
            h2h_data.get('first_meeting'),
            h2h_data.get('last_meeting'),
            h2h_data.get('dominance_ratio'),
            h2h_data.get('ace_percentage'),
            h2h_data.get('double_fault_percentage'),
            h2h_data.get('first_serve_in'),
            h2h_data.get('first_serve_percentage'),
            h2h_data.get('second_serve_percentage'),
            h2h_data.get('service_points_won'),
            h2h_data.get('return_points_won'),
            h2h_data.get('break_points_saved_percentage'),
            h2h_data.get('break_points_converted_percentage')
        )
        
        return self.execute_update(query, params) > 0
    
    # Méthodes utilitaires
    
    def get_last_update_time(self) -> Optional[datetime]:
        """Récupère la dernière date de mise à jour"""
        query = "SELECT MAX(updated_at) FROM players"
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(query)
                result = cursor.fetchone()
                return result[0] if result and result[0] else None
    
    def get_stats_summary(self) -> Dict:
        """Récupère un résumé des statistiques de la base de données"""
        queries = {
            'total_players': "SELECT COUNT(*) FROM players",
            'total_matches': "SELECT COUNT(*) FROM matches",
            'players_updated_today': "SELECT COUNT(*) FROM players WHERE DATE(updated_at) = CURRENT_DATE",
            'matches_today': "SELECT COUNT(*) FROM matches WHERE DATE(created_at) = CURRENT_DATE"
        }
        
        stats = {}
        for key, query in queries.items():
            with self.get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(query)
                    stats[key] = cursor.fetchone()[0]
        
        return stats
    
    def close(self):
        """Ferme le pool de connexions"""
        if self.connection_pool:
            self.connection_pool.closeall()
            logger.info("Pool de connexions PostgreSQL fermé") 