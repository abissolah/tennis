from django.urls import path
from . import views

app_name = 'players'

urlpatterns = [
    # Liste des joueurs
    path('players/', views.PlayerListView.as_view(), name='player-list'),
    
    # Détails d'un joueur
    path('players/<int:pk>/', views.PlayerDetailView.as_view(), name='player-detail'),
    
    # Comparaison de joueurs
    path('compare/', views.player_comparison, name='player-comparison'),
] 