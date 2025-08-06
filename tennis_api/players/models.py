from django.db import models
from django.utils import timezone


class Player(models.Model):
    """Modèle pour les joueurs de tennis - correspond à la table 'players'"""
    
    GENDER_CHOICES = [
        ('M', 'Homme'),
        ('F', 'Femme'),
    ]
    
    PLAYS_CHOICES = [
        ('right', 'Droitier'),
        ('left', 'Gaucher'),
    ]
    
    # Informations de base
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    full_name = models.CharField(max_length=200)
    player_url = models.CharField(max_length=500, unique=True)
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES)
    age = models.IntegerField(null=True, blank=True)
    
    # Classements et ratings
    elo_rating = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    atp_rank = models.IntegerField(null=True, blank=True)
    log_diff = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    
    # Caractéristiques
    plays = models.CharField(max_length=5, choices=PLAYS_CHOICES, null=True, blank=True)
    coached_by = models.CharField(max_length=200, blank=True, null=True)
    
    # Métadonnées
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'players'
        ordering = ['-elo_rating']
        verbose_name = "Joueur"
        verbose_name_plural = "Joueurs"
    
    def __str__(self):
        return self.full_name
    
    def get_gender_display(self):
        return dict(self.GENDER_CHOICES)[self.gender]
    
    def get_plays_display(self):
        return dict(self.PLAYS_CHOICES)[self.plays] if self.plays else None


class Match(models.Model):
    """Modèle pour les matchs - correspond à la table 'matches'"""
    
    RESULT_CHOICES = [
        ('W', 'Victoire'),
        ('L', 'Défaite'),
    ]
    
    # Relations
    player = models.ForeignKey(Player, on_delete=models.CASCADE, related_name='matches', db_column='player_id')
    
    # Informations du match
    opponent_name = models.CharField(max_length=200)
    match_date = models.DateField()
    tournament = models.CharField(max_length=200)
    surface = models.CharField(max_length=50)
    round = models.CharField(max_length=20)
    result = models.CharField(max_length=1, choices=RESULT_CHOICES)
    score = models.CharField(max_length=100, blank=True, null=True)
    
    # Statistiques du match
    dominance_ratio = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    ace_ratio = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    double_fault_ratio = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    first_serve_won_ratio = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    second_serve_won_ratio = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    break_points_saved = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    match_time = models.CharField(max_length=20, blank=True, null=True)
    
    # Métadonnées
    created_at = models.DateTimeField(default=timezone.now)
    
    class Meta:
        db_table = 'matches'
        ordering = ['-match_date']
        verbose_name = "Match"
        verbose_name_plural = "Matchs"
        unique_together = ['player', 'opponent_name', 'match_date', 'tournament', 'surface', 'round']
    
    def __str__(self):
        return f"{self.player.full_name} vs {self.opponent_name} - {self.tournament}"
    
    def get_result_display(self):
        return dict(self.RESULT_CHOICES)[self.result]


class SeasonStats(models.Model):
    """Modèle pour les statistiques saisonnières - correspond à la table 'season_stats'"""
    
    player = models.ForeignKey(Player, on_delete=models.CASCADE, related_name='season_stats', db_column='player_id')
    year = models.IntegerField()
    
    # Statistiques générales
    matches_played = models.IntegerField(default=0)
    wins = models.IntegerField(default=0)
    losses = models.IntegerField(default=0)
    win_percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    
    # Statistiques des sets
    sets_won = models.IntegerField(default=0)
    sets_lost = models.IntegerField(default=0)
    set_percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    
    # Statistiques des jeux
    games_won = models.IntegerField(default=0)
    games_lost = models.IntegerField(default=0)
    game_percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    
    # Statistiques des tie-breaks
    tiebreaks_won = models.IntegerField(default=0)
    tiebreaks_lost = models.IntegerField(default=0)
    tiebreak_percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    
    # Statistiques de service
    hold_percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    break_percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    ace_percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    double_fault_percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    first_serve_percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    second_serve_percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    
    # Statistiques des points
    service_points_won = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    return_points_won = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    total_points_won = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    dominance_ratio = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    
    # Métadonnées
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'season_stats'
        unique_together = ['player', 'year']
        ordering = ['-year']
        verbose_name = "Statistique saisonnière"
        verbose_name_plural = "Statistiques saisonnières"
    
    def __str__(self):
        return f"{self.player.full_name} - {self.year}"


class SurfaceStats(models.Model):
    """Modèle pour les statistiques par surface - correspond à la table 'surface_stats'"""
    
    player = models.ForeignKey(Player, on_delete=models.CASCADE, related_name='surface_stats', db_column='player_id')
    surface = models.CharField(max_length=50)
    
    # Statistiques générales
    matches_played = models.IntegerField(default=0)
    wins = models.IntegerField(default=0)
    losses = models.IntegerField(default=0)
    win_percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    
    # Statistiques des sets
    sets_won = models.IntegerField(default=0)
    sets_lost = models.IntegerField(default=0)
    set_percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    
    # Métadonnées
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'surface_stats'
        unique_together = ['player', 'surface']
        verbose_name = "Statistique par surface"
        verbose_name_plural = "Statistiques par surface"
    
    def __str__(self):
        return f"{self.player.full_name} - {self.surface}"


class HeadToHead(models.Model):
    """Modèle pour les statistiques head-to-head - correspond à la table 'head_to_head'"""
    
    player = models.ForeignKey(Player, on_delete=models.CASCADE, related_name='head_to_head', db_column='player_id')
    opponent_name = models.CharField(max_length=200)
    
    # Statistiques générales
    meetings = models.IntegerField(default=0)
    wins = models.IntegerField(default=0)
    losses = models.IntegerField(default=0)
    win_percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    
    # Statistiques des tie-breaks
    tiebreaks_played = models.IntegerField(default=0)
    tiebreaks_won = models.IntegerField(default=0)
    tiebreaks_lost = models.IntegerField(default=0)
    tiebreak_percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    
    # Dates des rencontres
    first_meeting = models.DateField(null=True, blank=True)
    last_meeting = models.DateField(null=True, blank=True)
    
    # Statistiques détaillées
    dominance_ratio = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    ace_percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    double_fault_percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    first_serve_in = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    first_serve_percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    second_serve_percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    service_points_won = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    return_points_won = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    break_points_saved_percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    break_points_converted_percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    
    # Métadonnées
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'head_to_head'
        unique_together = ['player', 'opponent_name']
        verbose_name = "Head-to-Head"
        verbose_name_plural = "Head-to-Head"
    
    def __str__(self):
        return f"{self.player.full_name} vs {self.opponent_name}" 