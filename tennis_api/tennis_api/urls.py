"""
URL configuration for tennis_api project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.http import JsonResponse

def api_root(request):
    """Page d'accueil de l'API"""
    return JsonResponse({
        'message': 'API Tennis Statistics',
        'version': '1.0',
        'endpoints': {
            'players': '/api/players/',
            'player_detail': '/api/players/{id}/',
            'comparison': '/api/compare/?player1={id1}&player2={id2}&surface={surface}',
        },
        'surfaces': ['Grass', 'Carpet', 'Clay', 'Hard'],
        'documentation': 'Consultez les endpoints ci-dessus pour utiliser l\'API'
    })

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', api_root, name='api-root'),
    path('api/', include('players.urls')),
]
