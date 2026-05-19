"""
Servicio de integración con Vinted para el bot
Proporciona funciones de búsqueda, análisis de precios, tendencias y más

CONFIGURACIÓN DE PROXY:
- PROXY_LIST: Lista de proxies para rotación
- PROXY_ROTATION: Activar/desactivar rotación

Variables de entorno:
- VINTED_PROXIES: proxies separados por coma (host:port,host:port)
"""

import logging
import time
import random
import threading
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from statistics import mean, median
import json
import os

logger = logging.getLogger(__name__)

# ═══════════════════════════════════════════════════════════════════
# CONFIGURACIÓN DE PROXIES
# ═══════════════════════════════════════════════════════════════════
class ProxyConfig:
    """Configuración de proxies para evitar bloqueos"""
    
    # Proxies por defecto (puedes agregar más)
    DEFAULT_PROXIES = [
        None,  # Sin proxy (intento directo primero)
    ]
    
    @classmethod
    def get_proxies(cls):
        """Obtiene lista de proxies desde env o default"""
        env_proxies = os.getenv('VINTED_PROXIES', '')
        if env_proxies:
            return [None] + env_proxies.split(',')
        return cls.DEFAULT_PROXIES


class ProxyRotator:
    """Rota entre diferentes proxies para evitar bans"""
    
    def __init__(self):
        self.proxies = ProxyConfig.get_proxies()
        self.current_index = 0
        self.failed_proxies = set()
        self._lock = threading.Lock()
    
    def get_next_proxy(self):
        """Obtiene el siguiente proxy disponible"""
        with self._lock:
            available = [p for p in self.proxies if p not in self.failed_proxies]
            if not available:
                # Reset si todos fallaron
                self.failed_proxies.clear()
                available = self.proxies
            
            proxy = available[self.current_index % len(available)]
            self.current_index += 1
            return proxy
    
    def mark_failed(self, proxy):
        """Marca un proxy como fallido"""
        with self._lock:
            if proxy:
                self.failed_proxies.add(proxy)
                logger.warning(f"Proxy marcado como fallido: {proxy}")


# Instancia global del proxy rotator
proxy_rotator = ProxyRotator()

# ═══════════════════════════════════════════════════════════════════
# CONFIGURACIÓN DE RATE LIMITING - AJUSTABLE
# ═══════════════════════════════════════════════════════════════════
class RateLimitConfig:
    """Configuración centralizada para rate limiting"""
    MAX_REQUESTS_PER_MINUTE = int(os.getenv('VINTED_MAX_REQUESTS_PER_MINUTE', '10'))
    MIN_DELAY_SECONDS = float(os.getenv('VINTED_MIN_DELAY_SECONDS', '1.5'))
    MAX_DELAY_SECONDS = float(os.getenv('VINTED_MAX_DELAY_SECONDS', '4.0'))
    CLEANUP_INTERVAL = 300  # 5 minutos
    
    @classmethod
    def validate(cls):
        """Valida que la configuración sea válida"""
        if cls.MIN_DELAY_SECONDS >= cls.MAX_DELAY_SECONDS:
            logger.warning(f"MIN_DELAY ({cls.MIN_DELAY_SECONDS}) >= MAX_DELAY ({cls.MAX_DELAY_SECONDS}). Ajustando.")
            cls.MAX_DELAY_SECONDS = cls.MIN_DELAY_SECONDS + 1.0
        if cls.MAX_REQUESTS_PER_MINUTE < 1:
            logger.warning(f"MAX_REQUESTS_PER_MINUTE ({cls.MAX_REQUESTS_PER_MINUTE}) < 1. Usando default.")
            cls.MAX_REQUESTS_PER_MINUTE = 10

RateLimitConfig.validate()

# ═══════════════════════════════════════════════════════════════════
# RATE LIMITER GLOBAL
# ═══════════════════════════════════════════════════════════════════
class RateLimiter:
    """
    Rate Limiter global para proteger contra bloqueos y bans.
    Implementa:
    - Delays aleatorios entre requests (human-like behavior)
    - Límite de requests por minuto
    - Thread-safe para uso concurrente
    """
    
    def __init__(self):
        self._request_timestamps: List[float] = []
        self._last_request_time: float = 0.0
        self._lock = threading.Lock()
        self._last_cleanup: float = time.time()
        
    def _cleanup_old_timestamps(self):
        """Limpia timestamps antiguos (> 1 minuto)"""
        now = time.time()
        if now - self._last_cleanup > RateLimitConfig.CLEANUP_INTERVAL:
            cutoff = now - 60
            with self._lock:
                self._request_timestamps = [ts for ts in self._request_timestamps if ts > cutoff]
                self._last_cleanup = now
    
    def _calculate_random_delay(self) -> float:
        """Calcula un delay aleatorio realista entre MIN y MAX"""
        delay = random.uniform(RateLimitConfig.MIN_DELAY_SECONDS, RateLimitConfig.MAX_DELAY_SECONDS)
        # Añadir variación adicional ocasional (20% de probabilidad)
        if random.random() < 0.2:
            delay += random.uniform(0.5, 1.5)
            logger.debug(f"Delay extendido aplicado: {delay:.2f}s")
        return delay
    
    def _check_rate_limit(self) -> bool:
        """Verifica si se ha excedido el límite de requests por minuto"""
        now = time.time()
        cutoff = now - 60
        with self._lock:
            recent_requests = len([ts for ts in self._request_timestamps if ts > cutoff])
            return recent_requests >= RateLimitConfig.MAX_REQUESTS_PER_MINUTE
    
    def wait_if_needed(self, operation_name: str = "request"):
        """
        Espera si es necesario antes de realizar un request.
        Implementa delays aleatorios y respeta el rate limit.
        
        Args:
            operation_name: Nombre de la operación para logging
        """
        self._cleanup_old_timestamps()
        
        # 1. Calcular delay aleatorio desde el último request
        now = time.time()
        time_since_last = now - self._last_request_time
        required_delay = self._calculate_random_delay()
        
        # 2. Verificar rate limit por minuto
        if self._check_rate_limit():
            wait_time = random.uniform(5.0, 10.0)  # Espera extendida
            logger.warning(
                f"🛡️ RATE LIMIT ACTIVADO: Límite de {RateLimitConfig.MAX_REQUESTS_PER_MINUTE} "
                f"requests/min excedido. Esperando {wait_time:.1f}s antes de {operation_name}"
            )
            time.sleep(wait_time)
            logger.info(f"✅ Rate limit reseteado. Continuando con {operation_name}")
        
        # 3. Aplicar delay normal si es necesario
        if time_since_last < required_delay:
            remaining_delay = required_delay - time_since_last
            logger.debug(f"⏱️ Delay aplicado: {remaining_delay:.2f}s antes de {operation_name}")
            time.sleep(remaining_delay)
        
        # 4. Registrar el request
        with self._lock:
            self._last_request_time = time.time()
            self._request_timestamps.append(self._last_request_time)
        
        logger.debug(f"✓ Request permitido: {operation_name}")
    
    def get_stats(self) -> Dict[str, Any]:
        """Retorna estadísticas del rate limiter"""
        now = time.time()
        cutoff = now - 60
        with self._lock:
            recent_count = len([ts for ts in self._request_timestamps if ts > cutoff])
        return {
            "requests_last_minute": recent_count,
            "max_requests_per_minute": RateLimitConfig.MAX_REQUESTS_PER_MINUTE,
            "min_delay": RateLimitConfig.MIN_DELAY_SECONDS,
            "max_delay": RateLimitConfig.MAX_DELAY_SECONDS,
            "approaching_limit": recent_count >= RateLimitConfig.MAX_REQUESTS_PER_MINUTE * 0.8
        }

# Instancia global del rate limiter
rate_limiter = RateLimiter()

# Intentar importar la librería de Vinted
try:
    from vinted_scraper import VintedScraper
    VINTED_AVAILABLE = True
except ImportError:
    VINTED_AVAILABLE = False

# Intentar importar Requests Scraper (más ligero que Selenium)
try:
    from requests_scraper import requests_scraper
    REQUESTS_AVAILABLE = True
    logger.info("✅ Requests scraper disponible")
except ImportError:
    REQUESTS_AVAILABLE = False

# Intentar importar Selenium
try:
    from selenium_scraper import selenium_scraper
    SELENIUM_AVAILABLE = True
except ImportError:
    SELENIUM_AVAILABLE = False

@dataclass
class VintedItem:
    """Representa un artículo de Vinted"""
    id: int
    title: str
    price: float
    currency: str
    brand: str
    size: str
    condition: str
    url: str
    photo_url: str
    photo_urls: List[str]
    description: Optional[str]
    seller_rating: float
    seller_reviews_count: int
    created_at: str
    
@dataclass
class PriceAnalysis:
    """Análisis de precios para un producto"""
    avg_price: float
    median_price: float
    min_price: float
    max_price: float
    count: int
    currency: str
    price_range: str
    recommendation: str

@dataclass
class SellerInfo:
    """Información de un vendedor"""
    username: str
    rating: float
    reviews_count: int
    items_count: int
    followers_count: int
    following_count: int
    verified: bool
    location: str
    bio: str

class VintedService:
    """Servicio principal para interactuar con Vinted"""

    def __init__(self):
        self.scraper = None
        self._rate_limiter = rate_limiter
        self._proxy_rotator = proxy_rotator
        self._offline_mode = False
        
        if VINTED_AVAILABLE:
            self._initialize_with_retry()
    
    def _initialize_with_retry(self):
        """Intenta inicializar con diferentes dominios y proxies"""
        domains = [
            "https://www.vinted.it",
            "https://www.vinted.fr", 
            "https://www.vinted.de",
            "https://www.vinted.com",
            "https://www.vinted.es"
        ]
        
        for domain in domains:
            try:
                logger.info(f"Intentando conectar con {domain}...")
                self.scraper = VintedScraper(domain)
                logger.info(f"✅ VintedService inicializado con {domain}")
                return True
            except Exception as e:
                error_str = str(e).lower()
                if '403' in error_str or 'forbidden' in error_str:
                    logger.warning(f"403 en {domain}, probando siguiente...")
                    time.sleep(1)
                else:
                    logger.error(f"Error con {domain}: {e}")
                    continue
        
        # Si todos fallaron, activar modo offline
        self._offline_mode = True
        logger.warning("🛡️ MODO OFFLINE - Todos los dominios bloqueados (403)")
        logger.warning("Configura proxies: export VINTED_PROXIES='proxy1:port,proxy2:port'")
        return False
    
    def _safe_request(self, operation_name: str, request_func, *args, **kwargs):
        """
        Ejecuta una request con rate limiting integrado.
        
        Args:
            operation_name: Nombre descriptivo de la operación
            request_func: Función a ejecutar
            *args, **kwargs: Argumentos para la función
            
        Returns:
            Resultado de request_func o None si hay error
        """
        # Aplicar rate limiting
        self._rate_limiter.wait_if_needed(operation_name)
        
        try:
            return request_func(*args, **kwargs)
        except Exception as e:
            # Detectar posibles bans o rate limiting del servidor
            error_str = str(e).lower()
            if any(keyword in error_str for keyword in ['403', '429', 'forbidden', 'rate limit', 'banned']):
                logger.error(f"🚨 POSIBLE BAN/BLOQUEO detectado en {operation_name}: {e}")
                # Pausa extendida de emergencia
                logger.warning("⏸️ Activando pausa de emergencia de 30s...")
                time.sleep(30)
            else:
                logger.error(f"Error en {operation_name}: {e}")
            return None
    
    def is_available(self) -> bool:
        """Verifica si el servicio está disponible - False en modo offline para activar demo"""
        # Si estamos en modo offline, retornar False para que se use el modo demo
        if self._offline_mode:
            return False
        return self.scraper is not None
    
    def search_items(self, query: str, brand: Optional[str] = None, **kwargs) -> List[VintedItem]:
        """Busca artículos - intenta requests, luego fallback a demo"""
        
        search_query = f"{query} {brand}" if brand else query
        limit = kwargs.get('limit', 10)
        
        # Intentar con Requests Scraper primero (más rápido y ligero)
        if REQUESTS_AVAILABLE:
            logger.info(f"🔍 Usando Requests scraper para: '{search_query}'")
            try:
                request_items = requests_scraper.search(search_query, limit=limit + 10) # Buscamos un poco más para filtrar
                if request_items:
                    results = []
                    for item_data in request_items:
                        # Post-filtrado por marca si se especificó
                        if brand and brand.lower() not in item_data['brand'].lower() and brand.lower() not in item_data['title'].lower():
                            continue
                            
                        item = VintedItem(
                            id=item_data['id'],
                            title=item_data['title'],
                            price=item_data['price'],
                            currency=item_data['currency'],
                            brand=item_data['brand'],
                            size=item_data['size'],
                            condition=item_data['condition'],
                            url=item_data['url'],
                            photo_url=item_data['photo_url'],
                            photo_urls=item_data.get('photo_urls', [item_data['photo_url']]),
                            description=item_data.get('description', ''),
                            seller_rating=item_data['seller_rating'],
                            seller_reviews_count=item_data['seller_reviews_count'],
                            created_at=item_data['created_at']
                        )
                        results.append(item)
                    
                    if results:
                        logger.info(f"✅ Encontrados {len(results)} artículos (filtrados por marca: {brand})")
                        return results[:limit]
            except Exception as e:
                logger.warning(f"Requests scraper falló: {e}")
        
        # Fallback a modo demo
        logger.info(f"Modo DEMO: Búsqueda simulada para '{search_query}'")
        return self._generate_demo_items(query, brand=brand)
    
    def _do_real_search(self, query: str, **kwargs):
        """Búsqueda real a Vinted"""
        params = {"search_text": query, "per_page": kwargs.get('limit', 10)}
        items = self.scraper.search(params)
        
        results = []
        for item in items:
            try:
                vinted_item = VintedItem(
                    id=item.id,
                    title=item.title or "Sin título",
                    price=float(item.price) if item.price else 0.0,
                    currency=item.currency or "EUR",
                    brand=item.brand or "Sin marca",
                    size=item.size or "Talla no especificada",
                    condition=self._translate_condition(getattr(item, 'status', None)),
                    url=item.url or "",
                    photo_url=item.photo or "",
                    photo_urls=[item.photo] if item.photo else [],
                    seller_rating=0.0,
                    seller_reviews_count=0,
                    created_at=str(getattr(item, 'created_at', ''))
                )
                results.append(vinted_item)
            except:
                continue
        return results
    
    def _generate_demo_items(self, query: str, brand: str = None) -> List[VintedItem]:
        """Genera items demo realistas basados en la query"""
        import random
        from datetime import datetime, timedelta
        
        # Palabras clave comunes para generar items realistas
        keywords = query.lower().split()
        
        # Templates de productos según keywords
        templates = [
            ("Zapatillas Nike Air Force", 45.0, 85.0, "Nike", "42", "Muy bueno"),
            ("Camiseta Adidas Original", 12.0, 25.0, "Adidas", "M", "Bueno"),
            ("Chaqueta Levis Denim", 35.0, 60.0, "Levi's", "L", "Muy bueno"),
            ("Bolso Guess", 25.0, 45.0, "Guess", "Única", "Nuevo"),
            ("Jersey Zara Knit", 15.0, 30.0, "Zara", "M", "Bueno"),
            ("Pantalón Tommy Hilfiger", 28.0, 55.0, "Tommy Hilfiger", "32", "Muy bueno"),
            ("Vestido H&M", 8.0, 20.0, "H&M", "S", "Bueno"),
            ("Sudadera Supreme", 65.0, 120.0, "Supreme", "L", "Nuevo"),
        ]
        
        items = []
        now = datetime.now()
        
        for i in range(min(5, random.randint(3, 8))):
            template = random.choice(templates)
            base_price = random.uniform(template[1], template[2])
            
            # Si se especificó marca, usar esa marca y ajustar título
            brand_name = brand if brand else template[3]
            title = template[0]
            if brand:
                title = f"{query.title()} {brand.title()}"
            elif any(kw in template[0].lower() for kw in keywords):
                title = f"{query.title()} - {template[0]}"
            elif query:
                title = f"{query.title()} similar - {template[0]}"
            
            item = VintedItem(
                id=10000000 + i,
                title=title[:50],
                price=round(base_price, 2),
                currency="EUR",
                brand=brand_name,
                size=template[4],
                condition=template[5],
                url=f"https://www.vinted.it/items/{10000000 + i}-demo-item",
                photo_url=f"https://images1.vinted.net/tc/01/01/{10000000 + i}.jpg",
                photo_urls=[
                    f"https://images1.vinted.net/tc/01/01/{10000000 + i}.jpg",
                    f"https://images1.vinted.net/tc/01/02/{10000000 + i}.jpg",
                    f"https://images1.vinted.net/tc/01/03/{10000000 + i}.jpg"
                ],
                description=f"Prenda de marca {brand_name} en excelente estado. Ideal para combinar con todo.",
                seller_rating=random.uniform(3.5, 5.0),
                seller_reviews_count=random.randint(5, 150),
                created_at=(now - timedelta(hours=random.randint(1, 72))).isoformat()
            )
            items.append(item)
        
        logger.info(f"Generados {len(items)} items demo para '{query}' (Marca: {brand})")
        return items
    
    def analyze_prices(self, query: str, brand: str = None, limit: int = 20) -> Optional[PriceAnalysis]:
        """
        Analiza precios de productos similares
        
        Args:
            query: Término de búsqueda
            brand: Marca específica
            limit: Número de artículos para análisis
            
        Returns:
            Análisis de precios o None si hay error
        """
        items = self.search_items(query, brand=brand, limit=limit)
        
        if not items or len(items) < 3:
            return None
        
        prices = [item.price for item in items]
        currency = items[0].currency if items else "EUR"
        
        avg_price = mean(prices)
        median_price = median(prices)
        min_price = min(prices)
        max_price = max(prices)
        
        # Generar rango de precios
        price_range = f"{min_price:.2f} - {max_price:.2f} {currency}"
        
        # Generar recomendación
        recommendation = self._generate_price_recommendation(
            avg_price, median_price, min_price, max_price, len(items)
        )
        
        return PriceAnalysis(
            avg_price=avg_price,
            median_price=median_price,
            min_price=min_price,
            max_price=max_price,
            count=len(items),
            currency=currency,
            price_range=price_range,
            recommendation=recommendation
        )
    
    def get_trends(self, category: str = None, limit: int = 20) -> Dict[str, Any]:
        """
        Obtiene tendencias de marcas y productos populares
        
        Args:
            category: Categoría específica
            limit: Número de artículos a analizar
            
        Returns:
            Diccionario con tendencias
        """
        # Buscar artículos recientes/populares
        items = self.search_items("", limit=limit)
        
        if not items:
            return {"error": "No se pudieron obtener tendencias"}
        
        # Analizar marcas más frecuentes
        brand_counts = {}
        condition_counts = {}
        price_ranges = {"budget": 0, "mid": 0, "premium": 0}
        
        for item in items:
            # Contar marcas
            brand = item.brand
            brand_counts[brand] = brand_counts.get(brand, 0) + 1
            
            # Contar condiciones
            condition = item.condition
            condition_counts[condition] = condition_counts.get(condition, 0) + 1
            
            # Clasificar por rango de precio
            if item.price < 20:
                price_ranges["budget"] += 1
            elif item.price < 50:
                price_ranges["mid"] += 1
            else:
                price_ranges["premium"] += 1
        
        # Top marcas
        top_brands = sorted(brand_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        
        return {
            "top_brands": top_brands,
            "condition_distribution": condition_counts,
            "price_ranges": price_ranges,
            "total_analyzed": len(items)
        }
    
    def get_seller_info(self, seller_id: str) -> Optional[SellerInfo]:
        """
        Obtiene información de un vendedor específico
        
        Args:
            seller_id: ID o username del vendedor
            
        Returns:
            Información del vendedor o None
        """
        # Nota: La API de pyVinted puede tener limitaciones para obtener info de vendedores
        # Esto es una implementación básica
        try:
            # Intentar obtener información del usuario
            # Esta funcionalidad puede requerir scraping adicional
            logger.info(f"Buscando información del vendedor: {seller_id}")
            
            # Por ahora, retornamos None ya que requiere implementación adicional
            return None
            
        except Exception as e:
            logger.error(f"Error al obtener info del vendedor: {e}")
            return None
    
    def _translate_condition(self, status: str) -> str:
        """Traduce el estado del producto"""
        translations = {
            "new": "Nuevo",
            "very_good": "Muy bueno",
            "good": "Bueno",
            "fair": "Aceptable",
            "poor": "Deficiente"
        }
        return translations.get(status, status) if status else "No especificado"
    
    def _generate_price_recommendation(
        self, avg: float, median: float, min_p: float, max_p: float, count: int
    ) -> str:
        """Genera una recomendación de precio basada en el análisis"""
        
        if count < 5:
            return "⚠️ Pocos datos disponibles. Investiga más antes de fijar precio."
        
        diff = avg - median
        
        if diff > avg * 0.1:
            return f"📊 Hay artículos sobrevalorados. Precio recomendado: {median:.2f} (mediana)"
        elif diff < -avg * 0.1:
            return f"📊 Precios competitivos. Precio recomendado: {avg:.2f} (promedio)"
        else:
            return f"✅ Mercado estable. Precio recomendado: {avg:.2f} - {median:.2f}"


# Instancia global del servicio
vinted_service = VintedService()
