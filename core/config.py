"""
Configuración del Bot de Telegram para Vinted
============================================
Módulo centralizado de configuración, logging y Safe Mode.
"""

import logging
import os
import sys
import json
from datetime import datetime, timezone
from typing import Any, Dict
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv(override=True)

# Limpiar variables locales que redirigen OpenAI a Ollama si existen
if os.getenv("OPENAI_BASE_URL") and ("127.0.0.1" in os.getenv("OPENAI_BASE_URL") or "localhost" in os.getenv("OPENAI_BASE_URL")):
    del os.environ["OPENAI_BASE_URL"]

# ============================================================================
# CONFIGURACIÓN SAFE MODE
# ============================================================================
SAFE_MODE = os.getenv('SAFE_MODE', 'false').lower() == 'true'
SAFE_MODE_MAX_VINTED_CALLS = int(os.getenv('SAFE_MODE_MAX_VINTED_CALLS', '5'))
SAFE_MODE_USE_CACHE = os.getenv('SAFE_MODE_USE_CACHE', 'true').lower() == 'true'

# ============================================================================
# CONFIGURACIÓN LOGGING
# ============================================================================
LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO').upper()
LOG_FORMAT = os.getenv('LOG_FORMAT', 'structured')


class StructuredFormatter(logging.Formatter):
    """Formatter para logs estructurados en formato JSON"""
    def format(self, record):
        log_data = {
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno,
        }
        if hasattr(record, 'extra_data'):
            log_data.update(record.extra_data)
        if record.exc_info:
            log_data['exception'] = self.formatException(record.exc_info)
        return json.dumps(log_data, ensure_ascii=False)


def setup_logging() -> logging.Logger:
    """Configura y retorna el logger principal"""
    logger = logging.getLogger(__name__)
    logger.setLevel(getattr(logging, LOG_LEVEL, logging.INFO))
    logger.handlers = []
    
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, LOG_LEVEL, logging.INFO))
    
    if LOG_FORMAT == 'structured':
        console_handler.setFormatter(StructuredFormatter())
    else:
        console_handler.setFormatter(
            logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        )
    
    logger.addHandler(console_handler)
    
    if SAFE_MODE:
        logger.warning(f"🛡️ SAFE_MODE: Límite {SAFE_MODE_MAX_VINTED_CALLS} llamadas/hora")
    
    return logger


logger = setup_logging()


# ============================================================================
# SAFE MODE MONITOR
# ============================================================================
class SafeModeMonitor:
    """Monitor para controlar llamadas externas en SAFE_MODE"""
    
    def __init__(self):
        self.vinted_calls = 0
        self.hour_start = datetime.now()
        self._cache: Dict[str, Any] = {}
    
    def reset_if_needed(self):
        """Resetea contadores si ha pasado una hora"""
        now = datetime.now()
        if (now - self.hour_start).total_seconds() >= 3600:
            logger.info("🔄 Reset SafeMode (nueva hora)")
            self.vinted_calls = 0
            self.hour_start = now
    
    def can_make_vinted_call(self) -> bool:
        """Verifica si se puede hacer una llamada a Vinted"""
        self.reset_if_needed()
        return not SAFE_MODE or self.vinted_calls < SAFE_MODE_MAX_VINTED_CALLS
    
    def register_vinted_call(self):
        """Registra una llamada a Vinted"""
        self.vinted_calls += 1
        logger.debug(f"Vinted call: {self.vinted_calls}/{SAFE_MODE_MAX_VINTED_CALLS}")
    
    def get_cache_key(self, prefix: str, *args) -> str:
        """Genera una clave de cache"""
        return f"{prefix}:{':'.join(str(arg) for arg in args)}"
    
    def get_cached(self, key: str):
        """Obtiene un valor del cache"""
        return self._cache.get(key)
    
    def set_cached(self, key: str, value: Any, ttl_hours: int = 24):
        """Guarda un valor en el cache con TTL"""
        self._cache[key] = {
            'value': value,
            'timestamp': datetime.now(),
            'ttl_hours': ttl_hours
        }
    
    def is_cache_valid(self, key: str) -> bool:
        """Verifica si el cache es válido"""
        if key not in self._cache:
            return False
        entry = self._cache[key]
        age = (datetime.now() - entry['timestamp']).total_seconds() / 3600
        return age < entry['ttl_hours']


# Instancia global del monitor
safe_monitor = SafeModeMonitor()
