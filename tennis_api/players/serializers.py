from rest_framework import serializers
from .models import Player, Match, SeasonStats, SurfaceStats, HeadToHead


class PlayerListSerializer(serializers.ModelSerializer):
    """Sérialiseur pour la liste des joueurs"""
    player_url = serializers.SerializerMethodField()
    
    class Meta:
        model = Player
        fields = ['id', 'first_name', 'last_name', 'player_url', 'gender', 'atp_rank', 'age']
    
    def get_player_url(self, obj):
        """Génère l'URL de l'API pour le joueur"""
        request = self.context.get('request')
        if request:
            return request.build_absolute_uri(f'/api/players/{obj.id}/')
        return f'/api/players/{obj.id}/'


class MatchSerializer(serializers.ModelSerializer):
    """Sérialiseur pour les matchs"""
    result_display = serializers.CharField(source='get_result_display', read_only=True)
    
    class Meta:
        model = Match
        fields = [
            'id', 'opponent_name', 'match_date', 'tournament', 'surface', 
            'round', 'result', 'result_display', 'score', 'dominance_ratio',
            'ace_ratio', 'double_fault_ratio', 'first_serve_won_ratio',
            'second_serve_won_ratio', 'break_points_saved', 'match_time'
        ]


class SeasonStatsSerializer(serializers.ModelSerializer):
    """Sérialiseur pour les statistiques saisonnières"""
    
    class Meta:
        model = SeasonStats
        fields = [
            'year', 'matches_played', 'wins', 'losses', 'win_percentage',
            'sets_won', 'sets_lost', 'set_percentage', 'games_won', 'games_lost',
            'game_percentage', 'tiebreaks_won', 'tiebreaks_lost', 'tiebreak_percentage',
            'hold_percentage', 'break_percentage', 'ace_percentage', 'double_fault_percentage',
            'first_serve_percentage', 'second_serve_percentage', 'service_points_won',
            'return_points_won', 'total_points_won', 'dominance_ratio'
        ]


class SurfaceStatsSerializer(serializers.ModelSerializer):
    """Sérialiseur pour les statistiques par surface"""
    
    class Meta:
        model = SurfaceStats
        fields = [
            'surface', 'matches_played', 'wins', 'losses', 'win_percentage',
            'sets_won', 'sets_lost', 'set_percentage'
        ]


class HeadToHeadSerializer(serializers.ModelSerializer):
    """Sérialiseur pour les statistiques head-to-head"""
    
    class Meta:
        model = HeadToHead
        fields = [
            'opponent_name', 'meetings', 'wins', 'losses', 'win_percentage',
            'tiebreaks_played', 'tiebreaks_won', 'tiebreaks_lost', 'tiebreak_percentage',
            'first_meeting', 'last_meeting', 'dominance_ratio', 'ace_percentage',
            'double_fault_percentage', 'first_serve_in', 'first_serve_percentage',
            'second_serve_percentage', 'service_points_won', 'return_points_won',
            'break_points_saved_percentage', 'break_points_converted_percentage'
        ]


class PlayerDetailSerializer(serializers.ModelSerializer):
    """Sérialiseur pour les détails d'un joueur"""
    gender_display = serializers.CharField(source='get_gender_display', read_only=True)
    plays_display = serializers.CharField(source='get_plays_display', read_only=True)
    recent_matches = serializers.SerializerMethodField()
    season_stats = serializers.SerializerMethodField()
    surface_stats = serializers.SerializerMethodField()
    head_to_head = serializers.SerializerMethodField()
    
    class Meta:
        model = Player
        fields = [
            'id', 'first_name', 'last_name', 'full_name', 'gender', 'gender_display',
            'age', 'elo_rating', 'atp_rank', 'log_diff', 'plays', 'plays_display',
            'coached_by', 'created_at', 'updated_at', 'recent_matches', 'season_stats',
            'surface_stats', 'head_to_head'
        ]
    
    def get_recent_matches(self, obj):
        """Récupère les 10 derniers matchs du joueur"""
        matches = obj.matches.all()[:10]
        return MatchSerializer(matches, many=True).data
    
    def get_season_stats(self, obj):
        """Récupère les statistiques saisonnières du joueur"""
        stats = obj.season_stats.all()
        return SeasonStatsSerializer(stats, many=True).data
    
    def get_surface_stats(self, obj):
        """Récupère les statistiques par surface du joueur"""
        stats = obj.surface_stats.all()
        return SurfaceStatsSerializer(stats, many=True).data
    
    def get_head_to_head(self, obj):
        """Récupère les statistiques head-to-head du joueur"""
        h2h = obj.head_to_head.all()
        return HeadToHeadSerializer(h2h, many=True).data


class PlayerComparisonSerializer(serializers.Serializer):
    """Sérialiseur pour la comparaison de joueurs"""
    player1 = PlayerDetailSerializer()
    player2 = PlayerDetailSerializer()
    surface = serializers.CharField()
    surface_stats_player1 = SurfaceStatsSerializer()
    surface_stats_player2 = SurfaceStatsSerializer()
    recent_form_player1 = serializers.ListField()
    recent_form_player2 = serializers.ListField()
    predicted_winner = serializers.CharField()
    confidence_score = serializers.FloatField()
    comparison_details = serializers.DictField() 