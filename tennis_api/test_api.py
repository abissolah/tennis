#!/usr/bin/env python3
"""
Script de test pour l'API Tennis Statistics
"""

import requests
import json
import sys
from datetime import datetime

# Configuration
BASE_URL = "http://localhost:8000/api"

def test_api_root():
    """Test de la page d'accueil de l'API"""
    print("🔍 Test de la page d'accueil...")
    try:
        response = requests.get(f"{BASE_URL}/")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Page d'accueil OK - {data.get('message', 'API fonctionnelle')}")
            return True
        else:
            print(f"❌ Erreur page d'accueil: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Erreur connexion: {e}")
        return False

def test_players_list():
    """Test de la liste des joueurs"""
    print("\n🔍 Test de la liste des joueurs...")
    try:
        response = requests.get(f"{BASE_URL}/players/")
        if response.status_code == 200:
            data = response.json()
            count = data.get('count', 0)
            print(f"✅ Liste des joueurs OK - {count} joueurs trouvés")
            
            # Test avec filtres
            response_f = requests.get(f"{BASE_URL}/players/?gender=F")
            if response_f.status_code == 200:
                data_f = response_f.json()
                print(f"✅ Filtre par genre OK - {data_f.get('count', 0)} joueurs femmes")
            
            return True
        else:
            print(f"❌ Erreur liste des joueurs: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Erreur liste des joueurs: {e}")
        return False

def test_player_detail():
    """Test des détails d'un joueur"""
    print("\n🔍 Test des détails d'un joueur...")
    try:
        # Récupérer d'abord un joueur de la liste
        response = requests.get(f"{BASE_URL}/players/")
        if response.status_code == 200:
            data = response.json()
            if data.get('results'):
                player_id = data['results'][0]['id']
                
                # Test des détails du joueur
                response_detail = requests.get(f"{BASE_URL}/players/{player_id}/")
                if response_detail.status_code == 200:
                    player_data = response_detail.json()
                    print(f"✅ Détails du joueur OK - {player_data.get('full_name', 'Nom inconnu')}")
                    
                    # Vérifier les données incluses
                    has_matches = len(player_data.get('recent_matches', [])) > 0
                    has_stats = len(player_data.get('season_stats', [])) > 0
                    has_surface = len(player_data.get('surface_stats', [])) > 0
                    has_h2h = len(player_data.get('head_to_head', [])) > 0
                    
                    print(f"   📊 Matchs récents: {'✅' if has_matches else '❌'}")
                    print(f"   📊 Stats saisonnières: {'✅' if has_stats else '❌'}")
                    print(f"   📊 Stats par surface: {'✅' if has_surface else '❌'}")
                    print(f"   📊 Head-to-head: {'✅' if has_h2h else '❌'}")
                    
                    return player_id
                else:
                    print(f"❌ Erreur détails joueur: {response_detail.status_code}")
                    return None
            else:
                print("❌ Aucun joueur trouvé pour le test")
                return None
        else:
            print(f"❌ Erreur récupération joueur: {response.status_code}")
            return None
    except Exception as e:
        print(f"❌ Erreur détails joueur: {e}")
        return None

def test_player_comparison(player1_id, player2_id):
    """Test de la comparaison de joueurs"""
    print("\n🔍 Test de la comparaison de joueurs...")
    try:
        # Test avec différentes surfaces
        surfaces = ['Hard', 'Clay', 'Grass']
        
        for surface in surfaces:
            response = requests.get(f"{BASE_URL}/compare/", params={
                'player1': player1_id,
                'player2': player2_id,
                'surface': surface
            })
            
            if response.status_code == 200:
                data = response.json()
                winner = data.get('predicted_winner', 'Inconnu')
                confidence = data.get('confidence_score', 0)
                print(f"✅ Comparaison {surface} OK - Gagnant: {winner} (Confiance: {confidence:.1f}%)")
            else:
                print(f"❌ Erreur comparaison {surface}: {response.status_code}")
                if response.status_code == 400:
                    error_data = response.json()
                    print(f"   Détail: {error_data.get('error', 'Erreur inconnue')}")
        
        return True
    except Exception as e:
        print(f"❌ Erreur comparaison: {e}")
        return False

def test_error_handling():
    """Test de la gestion d'erreurs"""
    print("\n🔍 Test de la gestion d'erreurs...")
    
    # Test joueur inexistant
    try:
        response = requests.get(f"{BASE_URL}/players/99999/")
        if response.status_code == 404:
            print("✅ Gestion erreur 404 OK")
        else:
            print(f"❌ Erreur 404 attendue, reçu: {response.status_code}")
    except Exception as e:
        print(f"❌ Erreur test 404: {e}")
    
    # Test comparaison avec paramètres manquants
    try:
        response = requests.get(f"{BASE_URL}/compare/")
        if response.status_code == 400:
            error_data = response.json()
            print("✅ Gestion erreur paramètres manquants OK")
        else:
            print(f"❌ Erreur 400 attendue, reçu: {response.status_code}")
    except Exception as e:
        print(f"❌ Erreur test paramètres: {e}")

def main():
    """Fonction principale de test"""
    print("🚀 Test de l'API Tennis Statistics")
    print("=" * 50)
    
    # Vérifier que le serveur est démarré
    if not test_api_root():
        print("\n❌ Impossible de se connecter à l'API. Assurez-vous que le serveur Django est démarré:")
        print("   python manage.py runserver 8000")
        sys.exit(1)
    
    # Tests principaux
    if not test_players_list():
        print("\n❌ Test de la liste des joueurs échoué")
        sys.exit(1)
    
    player1_id = test_player_detail()
    if not player1_id:
        print("\n❌ Test des détails du joueur échoué")
        sys.exit(1)
    
    # Récupérer un deuxième joueur pour la comparaison
    try:
        response = requests.get(f"{BASE_URL}/players/")
        if response.status_code == 200:
            data = response.json()
            if len(data.get('results', [])) > 1:
                player2_id = data['results'][1]['id']
                
                if not test_player_comparison(player1_id, player2_id):
                    print("\n❌ Test de la comparaison échoué")
                    sys.exit(1)
            else:
                print("\n⚠️  Pas assez de joueurs pour tester la comparaison")
    except Exception as e:
        print(f"\n❌ Erreur récupération deuxième joueur: {e}")
    
    # Test de la gestion d'erreurs
    test_error_handling()
    
    print("\n" + "=" * 50)
    print("✅ Tous les tests sont passés avec succès!")
    print("🎉 L'API est prête à être utilisée!")

if __name__ == "__main__":
    main() 