from rest_framework.permissions import BasePermission
from rest_framework.exceptions import PermissionDenied


class APIKeyRequired(BasePermission):
    """
    Permission qui exige une API key valide
    """
    
    def has_permission(self, request, view):
        # Vérifier si l'utilisateur a une API key valide
        if hasattr(request, 'auth') and request.auth:
            return True
        
        # Si aucune API key n'est requise (mode développement), autoriser
        if self.is_development_mode():
            return True
        
        raise PermissionDenied('API key requise')
    
    def is_development_mode(self):
        """
        Vérifie si l'API est en mode développement (pas d'API key requise)
        """
        from django.conf import settings
        # Si API_KEY_REQUIRED est True, forcer l'authentification même en mode DEBUG
        if getattr(settings, 'API_KEY_REQUIRED', False):
            return False
        # Sinon, autoriser en mode DEBUG
        return getattr(settings, 'DEBUG', False)


class OptionalAPIKey(BasePermission):
    """
    Permission qui accepte une API key optionnelle
    """
    
    def has_permission(self, request, view):
        # Toujours autoriser, l'API key est optionnelle
        return True 