from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.decorators import api_view
from django.shortcuts import get_object_or_404
from django.db.models import Q, Avg, Count
from django.http import Http404
import math
import os
import yaml

from .models import Player, Match, SeasonStats, SurfaceStats, HeadToHead
from .serializers import (
    PlayerListSerializer, PlayerDetailSerializer, PlayerComparisonSerializer,
    SurfaceStatsSerializer
)
from .permissions import APIKeyRequired, OptionalAPIKey

# Fonction utilitaire pour charger la config YAML
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def load_config():
    config_path = os.path.join(BASE_DIR, '..', '..', 'config', 'config.yaml')
    try:
        with open(config_path, 'r', encoding='utf-8') as file:
            return yaml.safe_load(file)
    except Exception:
        return {}

config = load_config()
comparison_weights = config.get('comparison_weights', {
    'ranking': 30,
    'surface': 40,
    'form': 20,
    'h2h': 10
})


class PlayerListView(generics.ListAPIView):
    """Vue pour la liste des joueurs"""
    serializer_class = PlayerListSerializer
    queryset = Player.objects.all().order_by('-elo_rating')
    permission_classes = [APIKeyRequired]
    
    def get_queryset(self):
        queryset = Player.objects.all().order_by('-elo_rating')
        
        # Filtres optionnels
        gender = self.request.query_params.get('gender', None)
        if gender:
            queryset = queryset.filter(gender=gender)
        
        # Recherche par nom
        search = self.request.query_params.get('search', None)
        if search:
            queryset = queryset.filter(
                Q(first_name__icontains=search) | 
                Q(last_name__icontains=search) | 
                Q(full_name__icontains=search)
            )
        
        return queryset


class PlayerDetailView(generics.RetrieveAPIView):
    """Vue pour les détails d'un joueur"""
    serializer_class = PlayerDetailSerializer
    queryset = Player.objects.all()
    permission_classes = [APIKeyRequired]


@api_view(['GET'])
def player_comparison(request):
    """
    Compare deux joueurs sur une surface donnée et prédit le gagnant
    """
    # Vérifier les permissions
    permission = APIKeyRequired()
    if not permission.has_permission(request, None):
        return Response({
            'error': 'API key requise'
        }, status=status.HTTP_401_UNAUTHORIZED)
    try:
        # Récupérer les paramètres
        player1_id = request.query_params.get('player1')
        player2_id = request.query_params.get('player2')
        surface = request.query_params.get('surface')
        
        if not all([player1_id, player2_id, surface]):
            return Response({
                'error': 'Les paramètres player1, player2 et surface sont requis'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Valider la surface
        valid_surfaces = ['Grass', 'Carpet', 'Clay', 'Hard']
        if surface not in valid_surfaces:
            return Response({
                'error': f'Surface invalide. Valeurs acceptées: {", ".join(valid_surfaces)}'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Récupérer les joueurs
        try:
            player1 = Player.objects.get(id=player1_id)
            player2 = Player.objects.get(id=player2_id)
        except Player.DoesNotExist:
            return Response({
                'error': 'Un ou les deux joueurs n\'existent pas'
            }, status=status.HTTP_404_NOT_FOUND)
        
        # Récupérer les statistiques de surface
        surface_stats_player1 = SurfaceStats.objects.filter(
            player=player1, surface=surface
        ).first()
        
        surface_stats_player2 = SurfaceStats.objects.filter(
            player=player2, surface=surface
        ).first()
        
        # Récupérer les 5 derniers matchs pour la forme
        recent_matches_player1 = Match.objects.filter(
            player=player1
        ).order_by('-match_date')[:5]
        
        recent_matches_player2 = Match.objects.filter(
            player=player2
        ).order_by('-match_date')[:5]
        
        # Calculer le score de forme (pourcentage de victoires sur les 5 derniers matchs)
        recent_form_player1 = []
        recent_form_player2 = []
        
        for match in recent_matches_player1:
            recent_form_player1.append({
                'opponent': match.opponent_name,
                'result': match.result,
                'tournament': match.tournament,
                'date': match.match_date,
                'surface': match.surface
            })
        
        for match in recent_matches_player2:
            recent_form_player2.append({
                'opponent': match.opponent_name,
                'result': match.result,
                'tournament': match.tournament,
                'date': match.match_date,
                'surface': match.surface
            })
        
        # Récupérer les statistiques de saison pour l'année en cours
        from datetime import datetime
        current_year = datetime.now().year
        season_stats_player1 = SeasonStats.objects.filter(player=player1, year=current_year).first()
        season_stats_player2 = SeasonStats.objects.filter(player=player2, year=current_year).first()
        
        # Algorithme de prédiction
        predicted_winner, confidence_score, comparison_details = predict_winner(
            player1, player2, surface, surface_stats_player1, surface_stats_player2,
            recent_form_player1, recent_form_player2, season_stats_player1, season_stats_player2
        )
        
        # Préparer la réponse
        comparison_data = {
            'player1': PlayerDetailSerializer(player1, context={'request': request}).data,
            'player2': PlayerDetailSerializer(player2, context={'request': request}).data,
            'surface': surface,
            'surface_stats_player1': SurfaceStatsSerializer(surface_stats_player1).data if surface_stats_player1 else None,
            'surface_stats_player2': SurfaceStatsSerializer(surface_stats_player2).data if surface_stats_player2 else None,
            'recent_form_player1': recent_form_player1,
            'recent_form_player2': recent_form_player2,
            'predicted_winner': predicted_winner,
            'confidence_score': confidence_score,
            'comparison_details': comparison_details
        }
        
        return Response(comparison_data)
        
    except Exception as e:
        return Response({
            'error': f'Erreur lors de la comparaison: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


def normalize_name(name):
    return name.replace('\xa0', ' ').replace('\u202f', ' ').replace('\u00a0', ' ').strip()


def predict_winner(player1, player2, surface, surface_stats_player1, surface_stats_player2, 
                  recent_form_player1, recent_form_player2, season_stats_player1, season_stats_player2):
    """
    Algorithme de prédiction du gagnant basé sur plusieurs facteurs
    """
    score_player1 = 0
    score_player2 = 0
    comparison_details = {}

    # Nouveau : dictionnaire de scores bruts par critère
    scores = {
        'classement': {'player1': None, 'player2': None},
        'surface': {'player1': None, 'player2': None},
        'forme': {'player1': None, 'player2': None},
        'h2h': {'player1': None, 'player2': None},
        'saison': {'player1': None, 'player2': None}
    }
    
    # 1. Classement ATP (pondération configurable)
    if player1.atp_rank and player2.atp_rank:
        rank_weight = comparison_weights['ranking']
        scores['classement']['player1'] = player1.atp_rank
        scores['classement']['player2'] = player2.atp_rank
        if player1.atp_rank < player2.atp_rank:
            score_player1 += rank_weight
            comparison_details['ranking_advantage'] = f"{player1.full_name} (classé #{player1.atp_rank})"
        else:
            score_player2 += rank_weight
            comparison_details['ranking_advantage'] = f"{player2.full_name} (classé #{player2.atp_rank})"
    else:
        comparison_details['ranking_advantage'] = "Données de classement insuffisantes"
    
    # 2. Statistiques sur la surface (pondération configurable)
    surface_weight = comparison_weights['surface']
    if surface_stats_player1 and surface_stats_player2:
        win_pct1 = surface_stats_player1.win_percentage or 0
        win_pct2 = surface_stats_player2.win_percentage or 0
        scores['surface']['player1'] = win_pct1
        scores['surface']['player2'] = win_pct2
        if win_pct1 > win_pct2:
            score_player1 += surface_weight
            comparison_details['surface_advantage'] = f"{player1.full_name} ({win_pct1:.1f}% vs {win_pct2:.1f}%)"
        else:
            score_player2 += surface_weight
            comparison_details['surface_advantage'] = f"{player2.full_name} ({win_pct2:.1f}% vs {win_pct1:.1f}%)"
    else:
        comparison_details['surface_advantage'] = "Données de surface insuffisantes"
    
    # 3. Forme récente (pondération configurable)
    form_weight = comparison_weights['form']
    recent_wins1 = sum(1 for match in recent_form_player1 if match['result'] == 'W')
    recent_wins2 = sum(1 for match in recent_form_player2 if match['result'] == 'W')
    form_pct1 = (recent_wins1 / len(recent_form_player1) * 100) if recent_form_player1 else 0
    form_pct2 = (recent_wins2 / len(recent_form_player2) * 100) if recent_form_player2 else 0
    scores['forme']['player1'] = form_pct1
    scores['forme']['player2'] = form_pct2
    if form_pct1 > form_pct2:
        score_player1 += form_weight
        comparison_details['recent_form_advantage'] = f"{player1.full_name} ({form_pct1:.1f}% vs {form_pct2:.1f}%)"
    else:
        score_player2 += form_weight
        comparison_details['recent_form_advantage'] = f"{player2.full_name} ({form_pct2:.1f}% vs {form_pct1:.1f}%)"
    
    # 4. Head-to-head (pondération configurable)
    h2h_weight = comparison_weights['h2h']
    norm_full_name1 = normalize_name(player1.full_name)
    norm_full_name2 = normalize_name(player2.full_name)
    h2h_player1 = HeadToHead.objects.filter(player=player1, opponent_name__istartswith=norm_full_name2).first()
    h2h_player2 = HeadToHead.objects.filter(player=player2, opponent_name__istartswith=norm_full_name1).first()
    print(f"[DEBUG H2H] player1={player1.full_name} vs player2={player2.full_name} => h2h_player1={getattr(h2h_player1, 'id', None)}, opponent_name={getattr(h2h_player1, 'opponent_name', None)}, meetings={getattr(h2h_player1, 'meetings', None)}, wins={getattr(h2h_player1, 'wins', None)}, losses={getattr(h2h_player1, 'losses', None)}")
    print(f"[DEBUG H2H] player2={player2.full_name} vs player1={player1.full_name} => h2h_player2={getattr(h2h_player2, 'id', None)}, opponent_name={getattr(h2h_player2, 'opponent_name', None)}, meetings={getattr(h2h_player2, 'meetings', None)}, wins={getattr(h2h_player2, 'wins', None)}, losses={getattr(h2h_player2, 'losses', None)}")
    print(f"[DEBUG FULLNAME] player1.full_name='{player1.full_name}' (repr: {repr(player1.full_name)})")
    print(f"[DEBUG FULLNAME] player2.full_name='{player2.full_name}' (repr: {repr(player2.full_name)})")
    h2h_opponents1 = list(HeadToHead.objects.filter(player=player1).values_list('opponent_name', flat=True))
    h2h_opponents2 = list(HeadToHead.objects.filter(player=player2).values_list('opponent_name', flat=True))
    print(f"[DEBUG OPPONENTS] player1={player1.full_name} opponents: {h2h_opponents1}")
    print(f"[DEBUG OPPONENTS] player2={player2.full_name} opponents: {h2h_opponents2}")
    h2h_win_pct1 = None
    h2h_win_pct2 = None
    if h2h_player1 and h2h_player1.meetings > 0:
        h2h_win_pct1 = (h2h_player1.wins / h2h_player1.meetings * 100) if h2h_player1.meetings > 0 else 0
        h2h_win_pct2 = 100 - h2h_win_pct1
        scores['h2h']['player1'] = h2h_win_pct1
        scores['h2h']['player2'] = h2h_win_pct2
        if h2h_win_pct1 > 50:
            score_player1 += h2h_weight
            comparison_details['h2h_advantage'] = f"{player1.full_name} ({h2h_win_pct1:.1f}% des confrontations)"
        elif h2h_win_pct1 < 50:
            score_player2 += h2h_weight
            comparison_details['h2h_advantage'] = f"{player2.full_name} ({h2h_win_pct2:.1f}% des confrontations)"
        else:
            comparison_details['h2h_advantage'] = "Égalité dans les confrontations directes"
    else:
        comparison_details['h2h_advantage'] = "Aucune confrontation directe"
        scores['h2h']['player1'] = None
        scores['h2h']['player2'] = None
    
    # 5. Performance sur la saison (pondération configurable)
    season_weight = comparison_weights.get('season', 0)
    season_pct1 = float(season_stats_player1.win_percentage) if season_stats_player1 and season_stats_player1.win_percentage is not None else 0
    season_pct2 = float(season_stats_player2.win_percentage) if season_stats_player2 and season_stats_player2.win_percentage is not None else 0
    scores['saison'] = {'player1': season_pct1, 'player2': season_pct2}
    if season_pct1 > season_pct2:
        score_player1 += season_weight
        comparison_details['season_advantage'] = f"{player1.full_name} ({season_pct1:.1f}% vs {season_pct2:.1f}%)"
    elif season_pct2 > season_pct1:
        score_player2 += season_weight
        comparison_details['season_advantage'] = f"{player2.full_name} ({season_pct2:.1f}% vs {season_pct1:.1f}%)"
    else:
        comparison_details['season_advantage'] = "Égalité sur la saison ou données manquantes"
    
    # Déterminer le gagnant
    if score_player1 > score_player2:
        predicted_winner = player1.full_name
        confidence_score = min(score_player1 / 100 * 100, 95)  # Max 95% de confiance
    elif score_player2 > score_player1:
        predicted_winner = player2.full_name
        confidence_score = min(score_player2 / 100 * 100, 95)
    else:
        # Départage par dernier affrontement direct (même correction)
        last_match = None
        last_winner = None
        h2h_player1 = HeadToHead.objects.filter(player=player1, opponent_name__istartswith=norm_full_name2).first()
        h2h_player2 = HeadToHead.objects.filter(player=player2, opponent_name__istartswith=norm_full_name1).first()
        print(f"[DEBUG H2H-TIEBREAK] player1={player1.full_name} vs player2={player2.full_name} => h2h_player1={getattr(h2h_player1, 'id', None)}, opponent_name={getattr(h2h_player1, 'opponent_name', None)}, meetings={getattr(h2h_player1, 'meetings', None)}, wins={getattr(h2h_player1, 'wins', None)}, losses={getattr(h2h_player1, 'losses', None)}")
        print(f"[DEBUG H2H-TIEBREAK] player2={player2.full_name} vs player1={player1.full_name} => h2h_player2={getattr(h2h_player2, 'id', None)}, opponent_name={getattr(h2h_player2, 'opponent_name', None)}, meetings={getattr(h2h_player2, 'meetings', None)}, wins={getattr(h2h_player2, 'wins', None)}, losses={getattr(h2h_player2, 'losses', None)}")
        if h2h_player1 and h2h_player2:
            # On prend le plus récent
            if h2h_player1.last_meeting and h2h_player2.last_meeting:
                if h2h_player1.last_meeting >= h2h_player2.last_meeting:
                    last_match = h2h_player1.last_meeting
                    last_winner = player1.full_name if h2h_player1.wins > h2h_player1.losses else player2.full_name
                else:
                    last_match = h2h_player2.last_meeting
                    last_winner = player2.full_name if h2h_player2.wins > h2h_player2.losses else player1.full_name
        if last_match and last_winner:
            predicted_winner = last_winner
            confidence_score = 55  # Légère confiance
            comparison_details['tiebreaker'] = f"Départage par dernier affrontement direct le {last_match}: vainqueur {last_winner}"
        else:
            predicted_winner = "Match équilibré"
            confidence_score = 50
            comparison_details['tiebreaker'] = "Impossible de départager : scores et confrontations à égalité"
    
    # Nouveau : scores multi-critères (valeurs brutes)
    comparison_details['scores'] = scores
    comparison_details['weights'] = dict(comparison_weights)
    
    return predicted_winner, confidence_score, comparison_details 