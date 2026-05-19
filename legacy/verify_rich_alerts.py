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

async def verify_rich_notification():
    print("--- Verificando Notificación Enriquecida ---")
    
    # Mock bot
    mock_bot = AsyncMock()
    service = AlertService(vinted_service, mock_bot)
    
    # Mock item con descripción y marca
    item = vinted_service._generate_demo_items("Nike", brand="Nike")[0]
    print(f"DEBUG: Item brand='{item.brand}', description='{item.description}'")
    alert = Alert(id=1, user_id=123, query="Nike", max_price=100, brand="Nike", created_at=None, last_check=None, active=True)
    
    # Capturar el mensaje enviado
    await service._send_notification(alert, item, 50, 50, 1, 1)
    
    # Verificar que se llamó a send_media_group (porque los items demo tienen 3 fotos)
    if mock_bot.send_media_group.called:
        args, kwargs = mock_bot.send_media_group.call_args
        media_group = kwargs.get('media')
        caption = media_group[0].caption
        print(f"Caption enviado:\n{caption}")
        
        # Verificaciones
        assert "Marca:" in caption
        assert "📝" in caption
        assert "vinted" in caption.lower()
        assert "Precio:" in caption
        print("✅ Notificación enriquecida verificada con éxito.")
    else:
        print("❌ Falló el envío de media group.")

if __name__ == "__main__":
    asyncio.run(verify_rich_notification())
