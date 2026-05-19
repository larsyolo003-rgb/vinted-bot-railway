"""
Gestor de Sesiones y Cookies para Vinted
========================================
Automatiza la obtención de cookies y tokens necesarios para realizar peticiones.
"""

import requests
import logging
import random
import time
import os
from typing import Dict, Optional

logger = logging.getLogger(__name__)

class VintedSessionManager:
    """Gestiona la sesión de Vinted para evitar bloqueos"""
    
    def __init__(self, base_url: str = "https://www.vinted.es"):
        self.base_url = base_url
        self.session = requests.Session()
        self.manual_cookie = os.getenv('VINTED_COOKIE', '')
        self.cookies: Dict[str, str] = {}
        self.csrf_token: Optional[str] = None
        self.last_refresh: float = 0
        self.refresh_interval = 1800  # 30 minutos
        
        self.user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36"
        ]
        self.current_ua = random.choice(self.user_agents)

    def _get_initial_cookies(self) -> bool:
        """Obtiene las cookies iniciales o usa la manual si existe"""
        if self.manual_cookie:
            logger.info("🍪 Usando cookie manual configurada en .env")
            # Parsear cookie string a dict
            self.cookies = {c.split('=')[0].strip(): c.split('=')[1].strip() for c in self.manual_cookie.split(';') if '=' in c}
            for k, v in self.cookies.items():
                self.session.cookies.set(k, v)
            self.last_refresh = time.time()
            return True

        try:
            headers = {
                "User-Agent": self.current_ua,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
                "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
                "Connection": "keep-alive"
            }
            
            logger.info(f"Obteniendo cookies de {self.base_url}...")
            # Petición inicial para obtener cookies
            response = self.session.get(self.base_url, headers=headers, timeout=15)
            
            if response.status_code == 200:
                self.cookies = self.session.cookies.get_dict()
                self.last_refresh = time.time()
                logger.info("✅ Cookies obtenidas con éxito")
                return True
            else:
                logger.error(f"❌ Error al obtener cookies: Status {response.status_code}")
                return False
        except Exception as e:
            logger.error(f"❌ Error en _get_initial_cookies: {e}")
            return False

    def get_headers(self) -> Dict[str, str]:
        """Retorna los headers necesarios para las peticiones API"""
        now = time.time()
        if not self.cookies or (now - self.last_refresh > self.refresh_interval):
            self._get_initial_cookies()
            
        headers = {
            "User-Agent": self.current_ua,
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
            "Referer": self.base_url,
            "X-Requested-With": "XMLHttpRequest",
            "Connection": "keep-alive"
        }
        
        # El token CSRF ya no siempre es necesario si las cookies son correctas
        return headers

# Instancia global
session_manager = VintedSessionManager()
