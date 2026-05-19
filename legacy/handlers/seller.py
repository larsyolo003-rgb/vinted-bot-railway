"""
Handlers Vendedor
=================
Handlers para análisis de vendedores.
Cada flujo limpia context.user_data al finalizar.
"""

from telegram import Update, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler
from core.config import logger
from core.i18n import MenuManager, VENDEDOR_QUERY
from seller_scoring import scoring_engine


async def vendedor_query_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Procesa análisis de vendedor"""
    username = update.message.text.strip()
    
    # Limpiar username si viene de URL
    if '/' in username:
        parts = username.split('/')
        username = parts[-1] if parts[-1] else parts[-2]
    
    # Quitar @ si está presente
    if username.startswith('@'):
        username = username[1:]
    
    try:
        score = scoring_engine.calculate_score(
            username=username, rating=4.5, reviews_count=50, items_count=20
        ) if scoring_engine else None
        
        if score:
            mensaje = f"👤 @{username}\n{scoring_engine.get_quick_summary(score)}"
        else:
            mensaje = "❌ Sistema no disponible"
        
        context.user_data.clear()
        await update.message.reply_text(
            mensaje,
            reply_markup=InlineKeyboardMarkup(MenuManager.get_menu_principal('es'))
        )
        
    except Exception as e:
        logger.error(f"Error analizando vendedor: {e}")
        context.user_data.clear()
        await update.message.reply_text(
            "❌ Error al analizar",
            reply_markup=InlineKeyboardMarkup(MenuManager.get_menu_principal('es'))
        )
    
    return ConversationHandler.END
