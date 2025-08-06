from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from django.conf import settings
import yaml
import os


class APIKeyAuthentication(BaseAuthentication):
    """
    Authentification simple basée sur une API key
    """
    
    def authenticate(self, request):
        # Récupérer l'API key depuis les headers ou les paramètres
        api_key = self.get_api_key(request)
        
        if not api_key:
            return None
        
        # Vérifier l'API key
        if self.is_valid_api_key(api_key):
            # Retourner un utilisateur anonyme et l'API key
            return (None, api_key)
        
        raise AuthenticationFailed('API key invalide')
    
    def get_api_key(self, request):
        """
        Récupère l'API key depuis les headers ou les paramètres de requête
        """
        # Vérifier dans les headers
        api_key = request.META.get('HTTP_X_API_KEY')
        if api_key:
            return api_key
        
        # Vérifier dans les paramètres de requête
        api_key = request.query_params.get('api_key')
        if api_key:
            return api_key
        
        # Vérifier dans le header Authorization
        auth_header = request.META.get('HTTP_AUTHORIZATION')
        if auth_header and auth_header.startswith('Bearer '):
            return auth_header.split(' ')[1]
        
        return None
    
    def is_valid_api_key(self, api_key):
        """
        Vérifie si l'API key est valide en la comparant avec celles du fichier de configuration
        """
        try:
            # Charger la configuration
            config_path = os.path.join(settings.BASE_DIR.parent, 'config', 'config.yaml')
            with open(config_path, 'r', encoding='utf-8') as file:
                config = yaml.safe_load(file)
            
            # Récupérer les API keys autorisées
            api_config = config.get('api', {})
            api_keys = api_config.get('api_keys', [])
            
            # Si aucune API key n'est configurée, autoriser toutes les requêtes
            if not api_keys:
                return True
            
            # Vérifier si l'API key est dans la liste
            return api_key in api_keys
            
        except Exception as e:
            # En cas d'erreur de configuration, refuser l'accès
            return False
    
    def authenticate_header(self, request):
        """
        Retourne le header d'authentification attendu
        """
        return 'APIKey realm="api"' 