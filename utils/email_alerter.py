"""
Module de gestion des alertes email pour le scraper de tennis
"""

import smtplib
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
import logging
from typing import List, Dict, Optional
import yaml
import os

logger = logging.getLogger(__name__)

class EmailAlerter:
    """Classe pour gérer l'envoi d'alertes par email"""
    
    def __init__(self, config_path: str = "config/config.yaml"):
        """Initialise l'alerteur email avec la configuration"""
        self.config = self._load_config(config_path)
        self.email_config = self.config.get('email_alerts', {})
        self.enabled = self.email_config.get('enabled', False)
        
        if not self.enabled:
            logger.info("Alertes email désactivées dans la configuration")
            return
            
        # Validation de la configuration
        self._validate_config()
        
        # Compteurs pour éviter le spam
        self.alert_counters = {}
        self.last_alert_time = {}
        
    def _load_config(self, config_path: str) -> Dict:
        """Charge la configuration depuis le fichier YAML"""
        try:
            with open(config_path, 'r', encoding='utf-8') as file:
                return yaml.safe_load(file)
        except Exception as e:
            logger.error(f"Erreur lors du chargement de la configuration: {e}")
            return {}
    
    def _validate_config(self):
        """Valide la configuration email"""
        required_fields = [
            'smtp_server', 'smtp_port', 'smtp_username', 
            'smtp_password', 'from_email', 'to_emails'
        ]
        
        for field in required_fields:
            if not self.email_config.get(field):
                raise ValueError(f"Configuration email manquante: {field}")
    
    def send_alert(self, alert_type: str, message: str, subject: str = None, 
                   priority: str = "normal") -> bool:
        """
        Envoie une alerte email
        
        Args:
            alert_type: Type d'alerte (site_unavailable, html_structure_changed, etc.)
            message: Message de l'alerte
            subject: Sujet personnalisé (optionnel)
            priority: Priorité (low, normal, high, critical)
            
        Returns:
            bool: True si l'email a été envoyé avec succès
        """
        if not self.enabled:
            logger.debug("Alertes email désactivées")
            return False
            
        # Vérifier si ce type d'alerte est activé
        alert_types = self.email_config.get('alert_types', {})
        if not alert_types.get(alert_type, False):
            logger.debug(f"Type d'alerte '{alert_type}' désactivé")
            return False
            
        # Vérifier les seuils pour éviter le spam
        if not self._should_send_alert(alert_type):
            logger.debug(f"Alerte '{alert_type}' ignorée (seuil atteint)")
            return False
            
        try:
            # Préparer le message
            email_subject = subject or f"{self.email_config['subject_prefix']} {alert_type.upper()}"
            email_body = self._format_message(alert_type, message, priority)
            
            # Envoyer l'email
            success = self._send_email(email_subject, email_body)
            
            if success:
                self._update_alert_counter(alert_type)
                logger.info(f"Alerte '{alert_type}' envoyée avec succès")
            else:
                logger.error(f"Échec de l'envoi de l'alerte '{alert_type}'")
                
            return success
            
        except Exception as e:
            logger.error(f"Erreur lors de l'envoi de l'alerte '{alert_type}': {e}")
            return False
    
    def _should_send_alert(self, alert_type: str) -> bool:
        """Vérifie si une alerte doit être envoyée selon les seuils"""
        thresholds = self.email_config.get('thresholds', {})
        consecutive_failures = thresholds.get('consecutive_failures', 3)
        
        # Vérifier le compteur d'alertes
        counter = self.alert_counters.get(alert_type, 0)
        if counter >= consecutive_failures:
            return False
            
        # Vérifier le délai depuis la dernière alerte
        last_time = self.last_alert_time.get(alert_type)
        if last_time:
            time_diff = (datetime.now() - last_time).total_seconds()
            min_interval = 300  # 5 minutes minimum entre alertes
            if time_diff < min_interval:
                return False
                
        return True
    
    def _update_alert_counter(self, alert_type: str):
        """Met à jour le compteur d'alertes"""
        self.alert_counters[alert_type] = self.alert_counters.get(alert_type, 0) + 1
        self.last_alert_time[alert_type] = datetime.now()
    
    def _format_message(self, alert_type: str, message: str, priority: str) -> str:
        """Formate le message email"""
        priority_icons = {
            "low": "🔵",
            "normal": "🟡", 
            "high": "🟠",
            "critical": "🔴"
        }
        
        icon = priority_icons.get(priority, "🟡")
        
        html_content = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .header {{ background-color: #f0f0f0; padding: 10px; border-radius: 5px; }}
                .content {{ margin: 20px 0; }}
                .footer {{ font-size: 12px; color: #666; margin-top: 20px; }}
                .priority-high {{ color: #d32f2f; }}
                .priority-critical {{ color: #c62828; font-weight: bold; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h2>{icon} Alerte Tennis Scraper</h2>
                <p><strong>Type:</strong> {alert_type.replace('_', ' ').title()}</p>
                <p><strong>Priorité:</strong> {priority.upper()}</p>
                <p><strong>Date:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
            </div>
            
            <div class="content">
                <h3>Détails de l'alerte:</h3>
                <p>{message}</p>
            </div>
            
            <div class="footer">
                <p>Cet email a été envoyé automatiquement par le système de monitoring du scraper de tennis.</p>
                <p>Pour désactiver les alertes, modifiez le fichier de configuration.</p>
            </div>
        </body>
        </html>
        """
        
        return html_content
    
    def _send_email(self, subject: str, html_content: str) -> bool:
        """Envoie l'email via SMTP"""
        try:
            # Créer le message
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = self.email_config['from_email']
            msg['To'] = ', '.join(self.email_config['to_emails'])
            
            # Ajouter le contenu HTML
            html_part = MIMEText(html_content, 'html')
            msg.attach(html_part)
            
            # Connexion SMTP
            context = ssl.create_default_context()
            
            with smtplib.SMTP(self.email_config['smtp_server'], self.email_config['smtp_port']) as server:
                server.starttls(context=context)
                server.login(self.email_config['smtp_username'], self.email_config['smtp_password'])
                
                # Envoyer l'email
                server.send_message(msg)
                
            return True
            
        except Exception as e:
            logger.error(f"Erreur SMTP: {e}")
            return False
    
    def reset_alert_counter(self, alert_type: str = None):
        """Réinitialise le compteur d'alertes"""
        if alert_type:
            self.alert_counters[alert_type] = 0
            self.last_alert_time[alert_type] = None
        else:
            self.alert_counters.clear()
            self.last_alert_time.clear()
    
    # Méthodes spécialisées pour différents types d'alertes
    
    def alert_site_unavailable(self, url: str, error: str):
        """Alerte quand le site n'est pas disponible"""
        message = f"""
        Le site de tennis n'est pas accessible.
        
        URL: {url}
        Erreur: {error}
        Heure: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        
        Vérifiez la connectivité réseau et l'état du site.
        """
        return self.send_alert("site_unavailable", message, priority="high")
    
    def alert_html_structure_changed(self, selector: str, expected_elements: int, found_elements: int):
        """Alerte quand la structure HTML a changé"""
        message = f"""
        La structure HTML du site a changé.
        
        Sélecteur: {selector}
        Éléments attendus: {expected_elements}
        Éléments trouvés: {found_elements}
        
        Le scraper peut ne pas fonctionner correctement.
        Une mise à jour du code peut être nécessaire.
        """
        return self.send_alert("html_structure_changed", message, priority="high")
    
    def alert_scraping_failed(self, operation: str, error: str, retry_count: int):
        """Alerte quand le scraping échoue"""
        message = f"""
        Échec du scraping après plusieurs tentatives.
        
        Opération: {operation}
        Erreur: {error}
        Nombre de tentatives: {retry_count}
        
        Vérifiez les logs pour plus de détails.
        """
        return self.send_alert("scraping_failed", message, priority="critical")
    
    def alert_database_error(self, operation: str, error: str):
        """Alerte pour les erreurs de base de données"""
        message = f"""
        Erreur de base de données détectée.
        
        Opération: {operation}
        Erreur: {error}
        
        Vérifiez la connexion à la base de données et les permissions.
        """
        return self.send_alert("database_error", message, priority="critical")
    
    def alert_no_new_data(self, days_without_data: int):
        """Alerte quand aucune nouvelle donnée n'est trouvée"""
        message = f"""
        Aucune nouvelle donnée trouvée depuis {days_without_data} jours.
        
        Cela peut indiquer:
        - Un problème avec le scraping
        - Le site n'a pas été mis à jour
        - Un changement dans la structure du site
        
        Vérifiez manuellement le site si nécessaire.
        """
        return self.send_alert("no_new_data", message, priority="normal")
    
    def alert_health_check_failed(self, metric: str, value: float, threshold: float):
        """Alerte pour les échecs de vérification de santé"""
        message = f"""
        Échec de la vérification de santé.
        
        Métrique: {metric}
        Valeur actuelle: {value}
        Seuil: {threshold}
        
        Le système peut ne pas fonctionner correctement.
        """
        return self.send_alert("health_check_failed", message, priority="high") 