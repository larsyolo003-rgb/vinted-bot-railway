import sys
import os
import asyncio
from unittest.mock import MagicMock, AsyncMock

# Añadir el directorio al path
sys.path.append(os.getcwd())

from core.session import session_manager
from requests_scraper import requests_scraper
from vinted_service import vinted_service
from alert_service import AlertService, Alert

async def verify_session_manager():
    print("--- Verificando SessionManager ---")
    headers = session_manager.get_headers()
    print(f"User-Agent: {headers.get('User-Agent')}")
    print(f"CSRF Token: {headers.get('x-csrf-token')}")
    if headers.get('User-Agent') and 'requests' not in headers.get('User-Agent').lower():
        print("✅ SessionManager genera headers realistas.")
    else:
        print("❌ SessionManager falló al generar headers.")

async def verify_brand_filtering():
    print("\n--- Verificando Filtrado por Marca ---")
    query = "Nike Air Force"
    brand = "Nike"
    
    # Test con items demo (ya que el scraper real podría fallar si Vinted bloquea)
    items = vinted_service._generate_demo_items(query, brand=brand)
    print(f"Generados {len(items)} items demo para '{query}' con marca '{brand}'")
    
    all_match = all(brand.lower() in item.brand.lower() or brand.lower() in item.title.lower() for item in items)
    if all_match:
        print(f"✅ Todos los items demo coinciden con la marca '{brand}'.")
    else:
        print(f"❌ Algunos items demo no coinciden.")

async def verify_alert_service_brand():
    print("\n--- Verificando AlertService con Marca ---")
    # Mock bot
    mock_bot = AsyncMock()
    service = AlertService(vinted_service, mock_bot)
    
    # Mock database para no escribir en disco
    service.db = MagicMock()
    service.db.create_alert.return_value = 123
    
    alert_id = service.create_alert(user_id=1, query="Reloj", max_price=100, brand="Casio")
    print(f"Alerta creada con ID: {alert_id}")
    
    service.db.create_alert.assert_called_with(1, "Reloj", 100, "Casio")
    print("✅ AlertService pasa correctamente el parámetro brand a la DB.")

if __name__ == "__main__":
    asyncio.run(verify_session_manager())
    asyncio.run(verify_brand_filtering())
    asyncio.run(verify_alert_service_brand())
