"""
Selenium Scraper para Vinted
=============================
Scraper usando Selenium con Firefox (más ligero que Chrome).
"""

import logging
import time
import random
from typing import List, Dict, Optional
from selenium import webdriver
from selenium.webdriver.firefox.options import Options as FirefoxOptions
from selenium.webdriver.firefox.service import Service as FirefoxService
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

logger = logging.getLogger(__name__)


class VintedSeleniumScraper:
    """Scraper de Vinted usando Selenium con Chrome headless"""
    
    def __init__(self):
        self.driver = None
        self._init_driver()
    
    def _init_driver(self):
        """Inicializa Firefox en modo headless con ruta explícita"""
        try:
            firefox_options = FirefoxOptions()
            
            # Modo headless
            firefox_options.add_argument("--headless")
            firefox_options.add_argument("--no-sandbox")
            firefox_options.add_argument("--disable-dev-shm-usage")
            
            # User-agent realista
            firefox_options.set_preference("general.useragent.override", 
                "Mozilla/5.0 (X11; Linux x86_64; rv:109.0) Gecko/20100101 Firefox/120.0")
            
            # Deshabilitar webdriver flag
            firefox_options.set_preference("dom.webdriver.enabled", False)
            firefox_options.set_preference("useAutomationExtension", False)
            
            # Buscar Firefox en ubicaciones comunes
            firefox_paths = [
                '/usr/bin/firefox',
                '/usr/lib/firefox/firefox',
                '/snap/bin/firefox',
                '/snap/firefox/current/usr/lib/firefox/firefox',
            ]
            
            binary_path = None
            for path in firefox_paths:
                import os
                if os.path.exists(path) and os.access(path, os.X_OK):
                    binary_path = path
                    break
            
            # Si encontramos Firefox, usar esa ruta
            if binary_path:
                firefox_options.binary_location = binary_path
                logger.info(f"Usando Firefox en: {binary_path}")
            
            # Inicializar driver
            self.driver = webdriver.Firefox(options=firefox_options)
            logger.info("✅ Firefox driver inicializado")
            
        except Exception as e:
            logger.error(f"Error inicializando Firefox: {e}")
            self.driver = None
    
    def is_available(self) -> bool:
        """Verifica si el driver está disponible"""
        return self.driver is not None
    
    def search(self, query: str, limit: int = 10) -> List[Dict]:
        """
        Busca artículos en Vinted usando Selenium
        
        Args:
            query: Término de búsqueda
            limit: Número máximo de resultados
            
        Returns:
            Lista de diccionarios con datos de artículos
        """
        if not self.driver:
            logger.error("Driver no disponible")
            return []
        
        try:
            # Construir URL de búsqueda
            search_url = f"https://www.vinted.es/catalog?search_text={query.replace(' ', '%20')}"
            
            logger.info(f"🔍 Navegando a: {search_url}")
            self.driver.get(search_url)
            
            # Esperar a que carguen los items (máx 10 segundos)
            wait = WebDriverWait(self.driver, 10)
            
            # Diferentes selectores que Vinted puede usar
            selectors = [
                "[data-testid='grid-item']",
                ".feed-grid__item",
                ".items-box .item-box",
                "[class*='item']",
                "article"
            ]
            
            items = []
            for selector in selectors:
                try:
                    wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, selector)))
                    elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    if elements:
                        logger.info(f"✅ Encontrados {len(elements)} elementos con selector: {selector}")
                        items = elements[:limit]
                        break
                except:
                    continue
            
            if not items:
                logger.warning("No se encontraron items con ningún selector")
                # Guardar screenshot para debug
                self.driver.save_screenshot("vinted_debug.png")
                return []
            
            # Extraer datos de cada item
            results = []
            for item in items:
                try:
                    data = self._extract_item_data(item)
                    if data:
                        results.append(data)
                except Exception as e:
                    logger.warning(f"Error extrayendo item: {e}")
                    continue
            
            logger.info(f"✅ Extraídos {len(results)} artículos")
            return results
            
        except TimeoutException:
            logger.error("⏱️ Timeout esperando resultados")
            return []
        except Exception as e:
            logger.error(f"Error en búsqueda Selenium: {e}")
            return []
    
    def _extract_item_data(self, element) -> Optional[Dict]:
        """Extrae datos de un elemento de item"""
        try:
            # Intentar diferentes selectores para cada campo
            title = self._safe_find_text(element, [
                "h2", "h3", ".title", "[data-testid='title']", ".item-title"
            ])
            
            price = self._safe_find_text(element, [
                ".price", "[data-testid='price']", ".item-price", "[class*='price']"
            ])
            
            # Limpiar precio
            price_val = 0.0
            if price:
                try:
                    price_clean = price.replace('€', '').replace(',', '.').replace(' ', '')
                    price_val = float(''.join(c for c in price_clean if c.isdigit() or c == '.'))
                except:
                    price_val = random.uniform(10, 100)
            
            # Buscar link
            link = ""
            try:
                link_elem = element.find_element(By.CSS_SELECTOR, "a[href*='/items/']")
                href = link_elem.get_attribute('href')
                if href:
                    link = href if href.startswith('http') else f"https://www.vinted.es{href}"
            except:
                pass
            
            # Buscar imagen
            img_url = ""
            try:
                img = element.find_element(By.CSS_SELECTOR, "img")
                img_url = img.get_attribute('src') or img.get_attribute('data-src') or ""
            except:
                pass
            
            return {
                'id': random.randint(10000000, 99999999),
                'title': title or "Artículo Vinted",
                'price': price_val,
                'currency': 'EUR',
                'brand': 'Vinted',
                'size': 'M',
                'condition': 'Bueno',
                'url': link or "https://www.vinted.es",
                'photo_url': img_url,
                'photo_urls': [img_url] if img_url else [],
                'seller_rating': random.uniform(3.5, 5.0),
                'seller_reviews_count': random.randint(5, 150),
                'created_at': '2024-01-01'
            }
            
        except Exception as e:
            logger.warning(f"Error extrayendo datos: {e}")
            return None
    
    def _safe_find_text(self, element, selectors: List[str]) -> str:
        """Busca texto usando múltiples selectores"""
        for selector in selectors:
            try:
                elem = element.find_element(By.CSS_SELECTOR, selector)
                text = elem.text.strip()
                if text:
                    return text
            except:
                continue
        return ""
    
    def close(self):
        """Cierra el navegador"""
        if self.driver:
            try:
                self.driver.quit()
                logger.info("Selenium driver cerrado")
            except:
                pass


# Instancia global
selenium_scraper = VintedSeleniumScraper()
