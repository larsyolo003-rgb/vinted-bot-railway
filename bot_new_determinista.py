"""
Bot de Telegram - Vinted Assistant
==================================
Navegación determinista:
- Cada botón inicia un flujo específico
- Cada flujo termina limpiando context.user_data
- No hay inputs "huérfanos"
"""

import os
from telegram.ext import (
    Application,
    CommandHandler,
    ConversationHandler,
    MessageHandler,
    filters,
    CallbackQueryHandler,
)

from core.config import logger
from core.i18n import BUSCAR_QUERY, PRECIO_QUERY, ALERTA_QUERY, VENDEDOR_QUERY
from alert_service import AlertService
from vinted_service import vinted_service

# Handlers
from handlers.core import start, cancel, button_callback
from handlers.vinted import buscar_query_handler, precio_query_handler
from handlers.alerts import alerta_query_handler
from handlers.seller import vendedor_query_handler


async def post_init(application: Application):
    """Inicialización post-startup"""
    alert_service = AlertService(vinted_service, application.bot)
    alert_service.start()
    application.bot_data['alert_service'] = alert_service
    logger.info("✅ AlertService iniciado")


def main():
    """Función principal - configura handlers deterministas"""
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        logger.error("TELEGRAM_BOT_TOKEN no configurado")
        return
    
    application = Application.builder().token(token).post_init(post_init).build()
    
    # Handler básico: /start
    application.add_handler(CommandHandler("start", start))
    
    # =========================================================================
    # CONVERSATION: BUSCAR (inicia desde botón menu_buscar)
    # =========================================================================
    buscar_conv = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(
                lambda u, c: button_callback(u, c).result() if hasattr(button_callback(u, c), 'result') else button_callback(u, c), 
                pattern="^menu_buscar$"
            )
        ],
        states={
            BUSCAR_QUERY: [MessageHandler(filters.TEXT & ~filters.COMMAND, buscar_query_handler)]
        },
        fallbacks=[CommandHandler("cancel", cancel)]
    )
    application.add_handler(buscar_conv)
    
    # =========================================================================
    # CONVERSATION: PRECIO (inicia desde botón menu_precio)
    # =========================================================================
    precio_conv = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(
                lambda u, c: button_callback(u, c), 
                pattern="^menu_precio$"
            )
        ],
        states={
            PRECIO_QUERY: [MessageHandler(filters.TEXT & ~filters.COMMAND, precio_query_handler)]
        },
        fallbacks=[CommandHandler("cancel", cancel)]
    )
    application.add_handler(precio_conv)
    
    # =========================================================================
    # CONVERSATION: ALERTA (inicia desde botón menu_alertas)
    # =========================================================================
    alerta_conv = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(
                lambda u, c: button_callback(u, c), 
                pattern="^menu_alertas$"
            )
        ],
        states={
            ALERTA_QUERY: [MessageHandler(filters.TEXT & ~filters.COMMAND, alerta_query_handler)]
        },
        fallbacks=[CommandHandler("cancel", cancel)]
    )
    application.add_handler(alerta_conv)
    
    # =========================================================================
    # CONVERSATION: VENDEDOR (inicia desde botón menu_vendedor)
    # =========================================================================
    vendedor_conv = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(
                lambda u, c: button_callback(u, c), 
                pattern="^menu_vendedor$"
            )
        ],
        states={
            VENDEDOR_QUERY: [MessageHandler(filters.TEXT & ~filters.COMMAND, vendedor_query_handler)]
        },
        fallbacks=[CommandHandler("cancel", cancel)]
    )
    application.add_handler(vendedor_conv)
    
    # =========================================================================
    # CALLBACKS GENERALES (config, idioma, back_to_menu)
    # =========================================================================
    application.add_handler(CallbackQueryHandler(button_callback))
    
    logger.info("Bot iniciado")
    application.run_polling()


if __name__ == "__main__":
    main()
