-- =====================================================
-- SCHEMA BASE DE DONNÉES TENNIS STATISTICS
-- =====================================================

-- Création de la base de données (à exécuter si nécessaire)
-- CREATE DATABASE tennis_stats;

-- Utilisation de la base de données
-- \c tennis_stats;

-- =====================================================
-- TYPES ENUM
-- =====================================================

-- Type pour le genre des joueurs
CREATE TYPE player_gender AS ENUM ('M', 'F');

-- Type pour le résultat des matchs
CREATE TYPE match_result AS ENUM ('W', 'L');

-- Type pour la main dominante
CREATE TYPE playing_hand AS ENUM ('right', 'left');

-- =====================================================
-- TABLE PLAYERS
-- =====================================================

CREATE TABLE players (
    id SERIAL PRIMARY KEY,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    full_name VARCHAR(200) NOT NULL,
    player_url VARCHAR(500) UNIQUE NOT NULL,
    gender player_gender NOT NULL,
    age INTEGER,
    elo_rating DECIMAL(6,2),
    atp_rank INTEGER,
    log_diff DECIMAL(6,2),
    plays playing_hand,
    coached_by VARCHAR(200),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Contraintes
    CONSTRAINT valid_age CHECK (age >= 0 AND age <= 100),
    CONSTRAINT valid_elo CHECK (elo_rating >= 0),
    CONSTRAINT valid_rank CHECK (atp_rank >= 0),
    CONSTRAINT valid_log_diff CHECK (log_diff >= -10 AND log_diff <= 10)
);

-- =====================================================
-- TABLE MATCHES
-- =====================================================

CREATE TABLE matches (
    id SERIAL PRIMARY KEY,
    player_id INTEGER NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    opponent_name VARCHAR(200) NOT NULL,
    match_date DATE NOT NULL,
    tournament VARCHAR(200) NOT NULL,
    surface VARCHAR(50) NOT NULL,
    round VARCHAR(20) NOT NULL,
    result match_result NOT NULL,
    score VARCHAR(100),
    dominance_ratio DECIMAL(5,2),
    ace_ratio DECIMAL(5,2),
    double_fault_ratio DECIMAL(5,2),
    first_serve_won_ratio DECIMAL(5,2),
    second_serve_won_ratio DECIMAL(5,2),
    break_points_saved DECIMAL(5,2),
    match_time VARCHAR(20),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Contraintes
    CONSTRAINT valid_ratios CHECK (
        dominance_ratio >= 0 AND dominance_ratio <= 100 AND
        ace_ratio >= 0 AND ace_ratio <= 100 AND
        double_fault_ratio >= 0 AND double_fault_ratio <= 100 AND
        first_serve_won_ratio >= 0 AND first_serve_won_ratio <= 100 AND
        second_serve_won_ratio >= 0 AND second_serve_won_ratio <= 100 AND
        break_points_saved >= 0 AND break_points_saved <= 100
    ),
    
    -- Contrainte d'unicité pour éviter les doublons
    UNIQUE(player_id, opponent_name, match_date, tournament, surface, round)
);

-- =====================================================
-- TABLE SEASON_STATS
-- =====================================================

CREATE TABLE season_stats (
    id SERIAL PRIMARY KEY,
    player_id INTEGER NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    year INTEGER NOT NULL,
    matches_played INTEGER DEFAULT 0,
    wins INTEGER DEFAULT 0,
    losses INTEGER DEFAULT 0,
    win_percentage DECIMAL(5,2),
    sets_won INTEGER DEFAULT 0,
    sets_lost INTEGER DEFAULT 0,
    set_percentage DECIMAL(5,2),
    games_won INTEGER DEFAULT 0,
    games_lost INTEGER DEFAULT 0,
    game_percentage DECIMAL(5,2),
    tiebreaks_won INTEGER DEFAULT 0,
    tiebreaks_lost INTEGER DEFAULT 0,
    tiebreak_percentage DECIMAL(5,2),
    hold_percentage DECIMAL(5,2),
    break_percentage DECIMAL(5,2),
    ace_percentage DECIMAL(5,2),
    double_fault_percentage DECIMAL(5,2),
    first_serve_percentage DECIMAL(5,2),
    second_serve_percentage DECIMAL(5,2),
    service_points_won DECIMAL(5,2),
    return_points_won DECIMAL(5,2),
    total_points_won DECIMAL(5,2),
    dominance_ratio DECIMAL(5,2),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Contraintes
    CONSTRAINT valid_year CHECK (year >= 1900 AND year <= 2100),
    CONSTRAINT valid_counts CHECK (
        matches_played >= 0 AND wins >= 0 AND losses >= 0 AND
        sets_won >= 0 AND sets_lost >= 0 AND
        games_won >= 0 AND games_lost >= 0 AND
        tiebreaks_won >= 0 AND tiebreaks_lost >= 0
    ),
    CONSTRAINT valid_percentages CHECK (
        win_percentage >= 0 AND win_percentage <= 100 AND
        set_percentage >= 0 AND set_percentage <= 100 AND
        game_percentage >= 0 AND game_percentage <= 100 AND
        tiebreak_percentage >= 0 AND tiebreak_percentage <= 100 AND
        hold_percentage >= 0 AND hold_percentage <= 100 AND
        break_percentage >= 0 AND break_percentage <= 100 AND
        ace_percentage >= 0 AND ace_percentage <= 100 AND
        double_fault_percentage >= 0 AND double_fault_percentage <= 100 AND
        first_serve_percentage >= 0 AND first_serve_percentage <= 100 AND
        second_serve_percentage >= 0 AND second_serve_percentage <= 100 AND
        service_points_won >= 0 AND service_points_won <= 100 AND
        return_points_won >= 0 AND return_points_won <= 100 AND
        total_points_won >= 0 AND total_points_won <= 100 AND
        dominance_ratio >= 0 AND dominance_ratio <= 100
    ),
    
    -- Contrainte d'unicité
    UNIQUE(player_id, year)
);

-- =====================================================
-- TABLE SURFACE_STATS
-- =====================================================

CREATE TABLE surface_stats (
    id SERIAL PRIMARY KEY,
    player_id INTEGER NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    surface VARCHAR(50) NOT NULL,
    matches_played INTEGER DEFAULT 0,
    wins INTEGER DEFAULT 0,
    losses INTEGER DEFAULT 0,
    win_percentage DECIMAL(5,2),
    sets_won INTEGER DEFAULT 0,
    sets_lost INTEGER DEFAULT 0,
    set_percentage DECIMAL(5,2),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Contraintes
    CONSTRAINT valid_surface_counts CHECK (
        matches_played >= 0 AND wins >= 0 AND losses >= 0 AND
        sets_won >= 0 AND sets_lost >= 0
    ),
    CONSTRAINT valid_surface_percentages CHECK (
        win_percentage >= 0 AND win_percentage <= 100 AND
        set_percentage >= 0 AND set_percentage <= 100
    ),
    
    -- Contrainte d'unicité
    UNIQUE(player_id, surface)
);

-- =====================================================
-- TABLE HEAD_TO_HEAD
-- =====================================================

CREATE TABLE head_to_head (
    id SERIAL PRIMARY KEY,
    player_id INTEGER NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    opponent_name VARCHAR(200) NOT NULL,
    meetings INTEGER DEFAULT 0,
    wins INTEGER DEFAULT 0,
    losses INTEGER DEFAULT 0,
    win_percentage DECIMAL(5,2),
    tiebreaks_played INTEGER DEFAULT 0,
    tiebreaks_won INTEGER DEFAULT 0,
    tiebreaks_lost INTEGER DEFAULT 0,
    tiebreak_percentage DECIMAL(5,2),
    first_meeting DATE,
    last_meeting DATE,
    dominance_ratio DECIMAL(5,2),
    ace_percentage DECIMAL(5,2),
    double_fault_percentage DECIMAL(5,2),
    first_serve_in DECIMAL(5,2),
    first_serve_percentage DECIMAL(5,2),
    second_serve_percentage DECIMAL(5,2),
    service_points_won DECIMAL(5,2),
    return_points_won DECIMAL(5,2),
    break_points_saved_percentage DECIMAL(5,2),
    break_points_converted_percentage DECIMAL(5,2),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Contraintes
    CONSTRAINT valid_h2h_counts CHECK (
        meetings >= 0 AND wins >= 0 AND losses >= 0 AND
        tiebreaks_played >= 0 AND tiebreaks_won >= 0 AND tiebreaks_lost >= 0
    ),
    CONSTRAINT valid_h2h_percentages CHECK (
        win_percentage >= 0 AND win_percentage <= 100 AND
        tiebreak_percentage >= 0 AND tiebreak_percentage <= 100 AND
        ace_percentage >= 0 AND ace_percentage <= 100 AND
        double_fault_percentage >= 0 AND double_fault_percentage <= 100 AND
        first_serve_in >= 0 AND first_serve_in <= 100 AND
        first_serve_percentage >= 0 AND first_serve_percentage <= 100 AND
        second_serve_percentage >= 0 AND second_serve_percentage <= 100 AND
        service_points_won >= 0 AND service_points_won <= 100 AND
        return_points_won >= 0 AND return_points_won <= 100 AND
        break_points_saved_percentage >= 0 AND break_points_saved_percentage <= 100 AND
        break_points_converted_percentage >= 0 AND break_points_converted_percentage <= 100
    ),
    CONSTRAINT valid_dates CHECK (
        first_meeting IS NULL OR last_meeting IS NULL OR first_meeting <= last_meeting
    ),
    
    -- Contrainte d'unicité
    UNIQUE(player_id, opponent_name)
);

-- =====================================================
-- INDEX POUR LES PERFORMANCES
-- =====================================================

-- Index sur les joueurs
CREATE INDEX idx_players_gender ON players(gender);
CREATE INDEX idx_players_elo_rating ON players(elo_rating DESC);
CREATE INDEX idx_players_atp_rank ON players(atp_rank);
CREATE INDEX idx_players_full_name ON players(full_name);

-- Index sur les matchs
CREATE INDEX idx_matches_player_id ON matches(player_id);
CREATE INDEX idx_matches_date ON matches(match_date);
CREATE INDEX idx_matches_surface ON matches(surface);
CREATE INDEX idx_matches_tournament ON matches(tournament);
CREATE INDEX idx_matches_player_date ON matches(player_id, match_date);

-- Index sur les statistiques saisonnières
CREATE INDEX idx_season_stats_player_id ON season_stats(player_id);
CREATE INDEX idx_season_stats_year ON season_stats(year);
CREATE INDEX idx_season_stats_player_year ON season_stats(player_id, year);

-- Index sur les statistiques de surface
CREATE INDEX idx_surface_stats_player_id ON surface_stats(player_id);
CREATE INDEX idx_surface_stats_surface ON surface_stats(surface);
CREATE INDEX idx_surface_stats_player_surface ON surface_stats(player_id, surface);

-- Index sur les head-to-head
CREATE INDEX idx_h2h_player_id ON head_to_head(player_id);
CREATE INDEX idx_h2h_opponent ON head_to_head(opponent_name);
CREATE INDEX idx_h2h_player_opponent ON head_to_head(player_id, opponent_name);

-- =====================================================
-- TRIGGERS POUR MISE À JOUR AUTOMATIQUE
-- =====================================================

-- Fonction pour mettre à jour le timestamp updated_at
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Triggers pour les tables avec updated_at
CREATE TRIGGER update_players_updated_at BEFORE UPDATE ON players
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_season_stats_updated_at BEFORE UPDATE ON season_stats
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_surface_stats_updated_at BEFORE UPDATE ON surface_stats
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_h2h_updated_at BEFORE UPDATE ON head_to_head
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- =====================================================
-- VUES UTILES POUR L'ANALYSE
-- =====================================================

-- Vue pour les statistiques récentes des joueurs
CREATE VIEW player_recent_stats AS
SELECT 
    p.id,
    p.full_name,
    p.gender,
    p.elo_rating,
    p.atp_rank,
    p.plays,
    ss.year,
    ss.matches_played,
    ss.wins,
    ss.losses,
    ss.win_percentage,
    ss.ace_percentage,
    ss.hold_percentage,
    ss.break_percentage,
    ss.dominance_ratio
FROM players p
LEFT JOIN season_stats ss ON p.id = ss.player_id
WHERE ss.year = (SELECT MAX(year) FROM season_stats WHERE player_id = p.id)
   OR ss.year IS NULL;

-- Vue pour les performances par surface
CREATE VIEW player_surface_performance AS
SELECT 
    p.id,
    p.full_name,
    p.gender,
    ss.surface,
    ss.matches_played,
    ss.wins,
    ss.losses,
    ss.win_percentage,
    ss.set_percentage
FROM players p
JOIN surface_stats ss ON p.id = ss.player_id
WHERE ss.matches_played >= 5; -- Au moins 5 matchs sur la surface

-- =====================================================
-- FONCTIONS UTILES
-- =====================================================

-- Fonction pour calculer le pourcentage de victoires
CREATE OR REPLACE FUNCTION calculate_win_percentage(wins INTEGER, losses INTEGER)
RETURNS DECIMAL AS $$
BEGIN
    IF wins + losses = 0 THEN
        RETURN NULL;
    END IF;
    RETURN ROUND((wins::DECIMAL / (wins + losses) * 100), 2);
END;
$$ LANGUAGE plpgsql;

-- Fonction pour obtenir les statistiques d'un joueur
CREATE OR REPLACE FUNCTION get_player_stats(player_id_param INTEGER)
RETURNS TABLE(
    player_name VARCHAR,
    current_elo DECIMAL,
    current_rank INTEGER,
    total_matches INTEGER,
    total_wins INTEGER,
    total_losses INTEGER,
    overall_win_percentage DECIMAL,
    surfaces_played TEXT[]
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        p.full_name,
        p.elo_rating,
        p.atp_rank,
        COALESCE(SUM(ss.matches_played), 0)::INTEGER,
        COALESCE(SUM(ss.wins), 0)::INTEGER,
        COALESCE(SUM(ss.losses), 0)::INTEGER,
        calculate_win_percentage(SUM(ss.wins), SUM(ss.losses)),
        ARRAY_AGG(DISTINCT sst.surface) FILTER (WHERE sst.surface IS NOT NULL)
    FROM players p
    LEFT JOIN season_stats ss ON p.id = ss.player_id
    LEFT JOIN surface_stats sst ON p.id = sst.player_id
    WHERE p.id = player_id_param
    GROUP BY p.id, p.full_name, p.elo_rating, p.atp_rank;
END;
$$ LANGUAGE plpgsql;

-- =====================================================
-- COMMENTAIRES POUR LA DOCUMENTATION
-- =====================================================

COMMENT ON TABLE players IS 'Table principale des joueurs de tennis avec leurs informations de base';
COMMENT ON TABLE matches IS 'Historique des matchs joués par chaque joueur';
COMMENT ON TABLE season_stats IS 'Statistiques saisonnières des joueurs';
COMMENT ON TABLE surface_stats IS 'Statistiques des joueurs par surface de jeu';
COMMENT ON TABLE head_to_head IS 'Statistiques head-to-head entre joueurs';

COMMENT ON COLUMN players.elo_rating IS 'Classement ELO du joueur';
COMMENT ON COLUMN players.atp_rank IS 'Classement ATP/WTA du joueur';
COMMENT ON COLUMN matches.dominance_ratio IS 'Ratio de domination: % de points de retour gagnés / % de points de service perdus';
COMMENT ON COLUMN matches.ace_ratio IS 'Pourcentage d''aces';
COMMENT ON COLUMN matches.double_fault_ratio IS 'Pourcentage de doubles fautes';

-- =====================================================
-- FIN DU SCHÉMA
-- ===================================================== 