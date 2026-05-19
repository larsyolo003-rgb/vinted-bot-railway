"""
VINTED VENDER PRO - Bot de Telegram (Vision IA + Vinted Scraping)
==================================================================
Flujo inteligente: Iniciar Venta → Foto → Confirmación IA → Costo de Compra → Análisis de Precios Vinted + IA
"""

import os
import warnings
warnings.filterwarnings("ignore", message=".*per_message.*", category=UserWarning)
from telegram.ext import (
    Application,
    CommandHandler,
    ConversationHandler,
    MessageHandler,
    filters,
    CallbackQueryHandler,
)

from core.config import logger
from core.i18n import PHOTO, CONFIRM_ID, PURCHASE_PRICE, EDIT_FIELD
from handlers.core import start, cancel, button_callback
from handlers.sell import (
    start_vender,
    photo_handler,
    confirm_id_handler,
    precio_handler,
    skip_precio,
    edit_text_handler,
    edit_callback_handler,
)


def main():
    """Configuración y arranque del bot."""
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        logger.error("❌ TELEGRAM_BOT_TOKEN no configurado en .env")
        return

    application = Application.builder().token(token).build()

    # ── Comandos básicos ─────────────────────────────────────────────────────
    application.add_handler(CommandHandler("start",  start))
    application.add_handler(CommandHandler("cancel", cancel))

    # ── Flujo de venta (ConversationHandler) ─────────────────────────────────
    vender_conv = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(start_vender, pattern="^menu_vender$"),
            CommandHandler("vender", start_vender),
        ],
        states={
            # Paso 1 – Recibir la foto del producto
            PHOTO: [
                MessageHandler(filters.PHOTO, photo_handler)
            ],

            # Paso 2 – Confirmación de datos identificados por Visión IA
            CONFIRM_ID: [
                CallbackQueryHandler(confirm_id_handler, pattern="^(confirm_ok|menu_vender|edit_brand|edit_model|edit_size|edit_condition|edit_color)$")
            ],

            # Paso de edición manual de campos
            EDIT_FIELD: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, edit_text_handler),
                CallbackQueryHandler(edit_callback_handler, pattern="^(set_size_.+|set_cond_.+|cancel_edit)$")
            ],

            # Paso 3 – Costo de compra (texto o saltar)
            PURCHASE_PRICE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, precio_handler),
                CallbackQueryHandler(skip_precio, pattern="^skip_precio$"),
            ],
        },
        fallbacks=[
            CommandHandler("cancel", cancel),
            CallbackQueryHandler(cancel,       pattern="^cancel_action$"),
            CallbackQueryHandler(button_callback, pattern="^back_to_menu$"),
        ],
        allow_reentry=True,
        per_message=False,
    )

    application.add_handler(vender_conv)

    # ── Callbacks generales (menú, ayuda, ajustes) ───────────────────────────
    application.add_handler(CallbackQueryHandler(button_callback))

    logger.info("🚀 Vinted Vender Pro — iniciado correctamente")
    application.run_polling()


if __name__ == "__main__":
    main()
