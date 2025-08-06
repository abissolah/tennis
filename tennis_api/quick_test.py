#!/usr/bin/env python3
"""
Test rapide de l'API avec authentification
"""

import requests

# Configuration
BASE_URL = "http://localhost:8000/api"
API_KEY = "tennis_api_key_2024_dev"

def test_protected_endpoints():
    """Test que les endpoints sont bien protégés"""
    print("🔒 Test de protection des endpoints...")
    
    # Test sans API key
    response = requests.get(f"{BASE_URL}/players/")
    print(f"  Sans API key: {response.status_code} - {response.json().get('detail', 'OK')}")
    
    # Test avec API key valide
    headers = {'X-API-Key': API_KEY}
    response = requests.get(f"{BASE_URL}/players/", headers=headers)
    print(f"  Avec API key: {response.status_code} - {len(response.json().get('results', []))} joueurs")
    
    # Test avec API key invalide
    headers = {'X-API-Key': 'invalid_key'}
    response = requests.get(f"{BASE_URL}/players/", headers=headers)
    print(f"  API key invalide: {response.status_code} - {response.json().get('detail', 'OK')}")

def test_different_auth_methods():
    """Test des différentes méthodes d'authentification"""
    print("\n🔑 Test des méthodes d'authentification...")
    
    # Méthode 1: Header X-API-Key
    headers = {'X-API-Key': API_KEY}
    response = requests.get(f"{BASE_URL}/players/", headers=headers)
    print(f"  Header X-API-Key: {response.status_code}")
    
    # Méthode 2: Paramètre api_key
    params = {'api_key': API_KEY}
    response = requests.get(f"{BASE_URL}/players/", params=params)
    print(f"  Paramètre api_key: {response.status_code}")
    
    # Méthode 3: Bearer token
    headers = {'Authorization': f'Bearer {API_KEY}'}
    response = requests.get(f"{BASE_URL}/players/", headers=headers)
    print(f"  Bearer token: {response.status_code}")

def test_comparison_endpoint():
    """Test de l'endpoint de comparaison"""
    print("\n🏆 Test de l'endpoint de comparaison...")
    
    headers = {'X-API-Key': API_KEY}
    params = {'player1': 995, 'player2': 996, 'surface': 'Hard'}
    
    response = requests.get(f"{BASE_URL}/compare/", headers=headers, params=params)
    
    if response.status_code == 200:
        data = response.json()
        winner = data.get('predicted_winner', 'Inconnu')
        confidence = data.get('confidence_score', 0)
        print(f"  ✅ Comparaison réussie")
        print(f"  🏆 Gagnant prédit: {winner}")
        print(f"  📊 Score de confiance: {confidence:.1f}%")
    else:
        print(f"  ❌ Erreur: {response.status_code}")

if __name__ == "__main__":
    print("🚀 Test rapide de l'API Tennis avec authentification")
    print("=" * 60)
    
    test_protected_endpoints()
    test_different_auth_methods()
    test_comparison_endpoint()
    
    print("\n" + "=" * 60)
    print("✅ Test terminé !")
    print(f"📝 API key utilisée: {API_KEY}")
    print("🔧 Pour modifier les API keys, éditez config/config.yaml") 