import asyncio
import logging
import sys
import os
from unittest.mock import MagicMock, AsyncMock

# Add current directory to path
sys.path.append('/home/yadied/Escritorio/bot vinted')

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

from vinted_service import VintedItem, vinted_service
from alert_service import AlertService, Alert

async def verify_multi_photo():
    logger.info("🧪 Iniciando verificación de soporte multi-foto...")
    
    # 1. Verificar extracción de fotos en modo Demo
    logger.info("1. Verificando VintedService (Modo Demo)...")
    items = vinted_service._generate_demo_items("test")
    
    if not items:
        logger.error("❌ No se generaron items demo")
        return
    
    item = items[0]
    logger.info(f"   Item: {item.title}")
    logger.info(f"   Photo URL principal: {item.photo_url}")
    logger.info(f"   Photo URLs (total {len(item.photo_urls)}): {item.photo_urls}")
    
    if len(item.photo_urls) < 2:
        logger.error("❌ El item demo no tiene múltiples fotos")
        return
    else:
        logger.info("✅ VintedService genera múltiples fotos correctamente")

    # 2. Verificar AlertService logic
    logger.info("2. Verificando lógica de AlertService...")
    
    # Mock bot
    mock_bot = AsyncMock()
    mock_bot.send_media_group = AsyncMock()
    mock_bot.send_message = AsyncMock()
    
    # Mock database
    alert_service = AlertService(vinted_service, mock_bot)
    
    # Mock alert
    mock_alert = MagicMock(spec=Alert)
    mock_alert.user_id = 123456
    
    # Test notification with multiple photos
    logger.info("   Probando envío con múltiples fotos...")
    await alert_service._send_notification(
        mock_alert, item, 50.0, 50.0, 1.0, 1.0
    )
    
    if mock_bot.send_media_group.called:
        logger.info("✅ AlertService usó send_media_group")
        args, kwargs = mock_bot.send_media_group.call_args
        media_group = kwargs.get('media', args[1] if len(args) > 1 else [])
        logger.info(f"   Total fotos en el grupo: {len(media_group)}")
        if media_group[0].caption:
             logger.info("   Caption detectado en la primera foto")
    else:
        logger.error("❌ AlertService NO usó send_media_group")
    
    # Test notification with single photo
    logger.info("   Probando envío con UNA sola foto...")
    # Create a new item copy or modify current one
    single_photo_item = items[0]
    single_photo_item.photo_urls = [single_photo_item.photo_url]
    
    await alert_service._send_notification(
        mock_alert, single_photo_item, 50.0, 50.0, 1.0, 1.0
    )
    
    if mock_bot.send_message.called:
        logger.info("✅ AlertService usó send_message para una sola foto (fallback)")
    else:
        logger.error("❌ AlertService NO usó send_message para fallback")

    logger.info("🚀 Verificación completada con éxito")

if __name__ == "__main__":
    asyncio.run(verify_multi_photo())
