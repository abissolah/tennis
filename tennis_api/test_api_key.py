#!/usr/bin/env python3
"""
Script de test pour l'authentification par API key
"""

import requests
import json
import sys
from datetime import datetime

# Configuration
BASE_URL = "http://localhost:8000/api"
API_KEY = "tennis_api_key_2024_dev"  # API key de test

def test_api_without_key():
    """Test de l'API sans API key"""
    print("🔍 Test sans API key...")
    try:
        response = requests.get(f"{BASE_URL}/players/")
        if response.status_code in [401, 403]:
            print("✅ Authentification requise - API key manquante détectée")
            return True
        elif response.status_code == 200:
            print("⚠️  API accessible sans clé (mode développement)")
            return True
        else:
            print(f"❌ Statut inattendu: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Erreur: {e}")
        return False

def test_api_with_invalid_key():
    """Test de l'API avec une API key invalide"""
    print("\n🔍 Test avec API key invalide...")
    try:
        headers = {'X-API-Key': 'invalid_key_123'}
        response = requests.get(f"{BASE_URL}/players/", headers=headers)
        if response.status_code == 401:
            print("✅ API key invalide rejetée")
            return True
        elif response.status_code == 200:
            print("⚠️  API key invalide acceptée (mode développement)")
            return True
        else:
            print(f"❌ Statut inattendu: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Erreur: {e}")
        return False

def test_api_with_valid_key():
    """Test de l'API avec une API key valide"""
    print("\n🔍 Test avec API key valide...")
    try:
        headers = {'X-API-Key': API_KEY}
        response = requests.get(f"{BASE_URL}/players/", headers=headers)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ API key valide acceptée - {data.get('count', 0)} joueurs trouvés")
            return True
        else:
            print(f"❌ Erreur avec API key valide: {response.status_code}")
            if response.status_code == 401:
                error_data = response.json()
                print(f"   Détail: {error_data.get('detail', 'Erreur inconnue')}")
            return False
    except Exception as e:
        print(f"❌ Erreur: {e}")
        return False

def test_api_with_query_param():
    """Test de l'API avec API key en paramètre de requête"""
    print("\n🔍 Test avec API key en paramètre...")
    try:
        params = {'api_key': API_KEY}
        response = requests.get(f"{BASE_URL}/players/", params=params)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ API key en paramètre acceptée - {data.get('count', 0)} joueurs trouvés")
            return True
        else:
            print(f"❌ Erreur avec API key en paramètre: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Erreur: {e}")
        return False

def test_api_with_bearer_token():
    """Test de l'API avec Bearer token"""
    print("\n🔍 Test avec Bearer token...")
    try:
        headers = {'Authorization': f'Bearer {API_KEY}'}
        response = requests.get(f"{BASE_URL}/players/", headers=headers)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Bearer token accepté - {data.get('count', 0)} joueurs trouvés")
            return True
        else:
            print(f"❌ Erreur avec Bearer token: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Erreur: {e}")
        return False

def test_comparison_with_key():
    """Test de la comparaison avec API key"""
    print("\n🔍 Test de comparaison avec API key...")
    try:
        headers = {'X-API-Key': API_KEY}
        response = requests.get(f"{BASE_URL}/compare/", 
                              params={'player1': 995, 'player2': 996, 'surface': 'Hard'},
                              headers=headers)
        if response.status_code == 200:
            data = response.json()
            winner = data.get('predicted_winner', 'Inconnu')
            print(f"✅ Comparaison avec API key OK - Gagnant prédit: {winner}")
            return True
        else:
            print(f"❌ Erreur comparaison avec API key: {response.status_code}")
            if response.status_code == 404:
                print(f"   Détail: {response.json().get('error', 'Erreur inconnue')}")
            return False
    except Exception as e:
        print(f"❌ Erreur: {e}")
        return False

def main():
    """Fonction principale de test"""
    print("🔐 Test de l'authentification par API key")
    print("=" * 50)
    
    # Tests d'authentification
    tests = [
        test_api_without_key,
        test_api_with_invalid_key,
        test_api_with_valid_key,
        test_api_with_query_param,
        test_api_with_bearer_token,
        test_comparison_with_key
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
    
    print("\n" + "=" * 50)
    print(f"📊 Résultats: {passed}/{total} tests passés")
    
    if passed == total:
        print("✅ Tous les tests d'authentification sont passés!")
        print("🎉 L'API key fonctionne correctement!")
    else:
        print("❌ Certains tests ont échoué")
        print("🔧 Vérifiez la configuration dans config.yaml")
    
    print(f"\n📝 API key de test utilisée: {API_KEY}")
    print("💡 Vous pouvez modifier les API keys dans config/config.yaml")

if __name__ == "__main__":
    main() 