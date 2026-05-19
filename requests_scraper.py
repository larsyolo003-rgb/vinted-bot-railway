"""
Requests Scraper para Vinted
==============================
Scraper usando requests con headers realistas (más simple que Selenium).
"""

import logging
import requests
import json
import random
from typing import List, Dict, Optional
from bs4 import BeautifulSoup
import time

logger = logging.getLogger(__name__)


from core.session import session_manager


class VintedRequestsScraper:
    """Scraper de Vinted usando requests (más ligero que Selenium)"""
    
    def __init__(self):
        # Compartir la misma sesión con cookies activas de session_manager para evitar 401
        self.session = session_manager.session
        self.base_url = "https://www.vinted.es"
    
    def is_available(self) -> bool:
        """Verifica si el scraper está funcionando"""
        try:
            headers = session_manager.get_headers()
            response = self.session.get(self.base_url, headers=headers, timeout=10)
            return response.status_code == 200
        except:
            return False
    
    def search(self, query: str, limit: int = 10) -> List[Dict]:
        """
        Busca artículos en Vinted con reintentos y lógica mejorada
        """
        for attempt in range(3):
            try:
                # Construir URL de búsqueda
                search_url = f"{self.base_url}/api/v2/catalog/items"
                params = {
                    "search_text": query,
                    "per_page": limit,
                    "order": "newest_first",
                    "catalog_ids": "", # Se puede expandir para categorías
                    "color_ids": "",
                    "brand_ids": "",
                    "size_ids": "",
                    "material_ids": "",
                    "video_game_rating_ids": "",
                    "status_ids": "",
                    "is_for_swap": "0",
                    "page": "1"
                }
                
                logger.info(f"🔍 [Intento {attempt+1}] Buscando en Vinted: {query}")
                
                headers = session_manager.get_headers()
                response = self.session.get(search_url, params=params, headers=headers, timeout=15)
                
                if response.status_code == 200:
                    data = response.json()
                    items = data.get("items", [])
                    
                    if not items and attempt < 2:
                        logger.warning("No se encontraron items, reintentando...")
                        time.sleep(2)
                        continue

                    results = []
                    for item in items[:limit]:
                        try:
                            # Extraer datos con mayor seguridad
                            photos = item.get("photos", [])
                            photo_url = photos[0].get("url", "") if photos else ""
                            
                            result = {
                                "id": item.get("id"),
                                "title": item.get("title", "Sin título"),
                                "price": float(item.get("price", {}).get("amount", "0")),
                                "currency": item.get("price", {}).get("currency", "EUR"),
                                "brand": item.get("brand_title", "Sin marca"),
                                "size": item.get("size_title", "Talla no especificada"),
                                "condition": self._translate_condition(item.get("status_id", "")),
                                "url": item.get("url", ""),
                                "photo_url": photo_url,
                                "photo_urls": [p.get("url", "") for p in photos],
                                "description": item.get("description", ""),
                                "seller_rating": item.get("user", {}).get("feedback_reputation", 0),
                                "seller_reviews_count": item.get("user", {}).get("feedback_count", 0),
                                "created_at": item.get("created_at_ts", "")
                            }
                            results.append(result)
                        except Exception as e:
                            logger.debug(f"Error procesando item individual: {e}")
                            continue
                    
                    if results:
                        logger.info(f"✅ Encontrados {len(results)} artículos")
                        return results
                
                elif response.status_code == 403:
                    logger.error("🚨 403 FORBIDDEN - Vinted ha bloqueado la sesión")
                    # Forzar refresco de cookies en el siguiente intento
                    session_manager.cookies = {}
                    time.sleep(3)
                
                else:
                    logger.warning(f"Error en API Vinted: Status {response.status_code}")
                    time.sleep(1)

            except Exception as e:
                logger.error(f"Error en intento {attempt+1}: {e}")
                time.sleep(2)
        
        return []
    
    def _translate_condition(self, status: str) -> str:
        """Traduce el estado del producto"""
        translations = {
            "brand_new": "Nuevo",
            "new": "Nuevo",
            "very_good": "Muy bueno",
            "good": "Bueno",
            "fair": "Aceptable",
            "poor": "Deficiente"
        }
        return translations.get(status, status) if status else "No especificado"


# Instancia global
requests_scraper = VintedRequestsScraper()
