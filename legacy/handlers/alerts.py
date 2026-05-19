import re
import logging
from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ContextTypes, ConversationHandler
from core.config import logger

from core.i18n import MenuManager, ALERTA_QUERY, BRAND_QUERY


def is_vinted_url(text: str) -> bool:
    """Verifica si el texto es una URL de Vinted"""
    return bool(re.search(r'vinted\.(it|es|fr|de|uk|com)/items/\d+', text))


async def alerta_query_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Primer paso: Recibe la query o URL"""
    query = update.message.text
    context.user_data['alert_query'] = query
    
    # Botón para omitir marca
    keyboard = [[InlineKeyboardButton("⏭️ Omitir marca (Todas)", callback_data="skip_brand")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        "🏷️ **¿Alguna marca en específico?**\n\nEscribe la marca o pulsa el botón para buscar todas:",
        parse_mode='Markdown',
        reply_markup=reply_markup
    )
    return BRAND_QUERY


async def brand_callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Maneja el botón de omitir marca"""
    query = update.callback_query
    await query.answer()
    
    context.user_data['alert_brand'] = None
    return await finaliza_creacion_alerta(update, context)


async def brand_text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Maneja el texto de la marca"""
    context.user_data['alert_brand'] = update.message.text
    return await finaliza_creacion_alerta(update, context)


async def finaliza_creacion_alerta(update, context):
    """Finaliza el proceso de creación de alerta"""
    user_id = update.effective_user.id
    query = context.user_data.get('alert_query')
    brand = context.user_data.get('alert_brand')
    
    alert_service = context.bot_data.get('alert_service')
    
    # Procesar query (misma lógica que antes para URLs y precio max)
    original_query = query
    max_price = None
    
    if is_vinted_url(query):
        url_parts = query.split('/')
        if len(url_parts) >= 5:
            slug = url_parts[-1]
            title_parts = slug.split('-')
            if title_parts[0].isdigit():
                title_parts = title_parts[1:]
            query = ' '.join(title_parts).title()
    else:
        words = query.split()
        for i, word in enumerate(words):
            if word.lower() == 'max' and i + 1 < len(words):
                try:
                    max_price = float(words[i + 1])
                    query = ' '.join(words[:i])
                    break
                except ValueError:
                    pass

    try:
        alert_service.create_alert(
            user_id=user_id,
            query=query,
            max_price=max_price,
            brand=brand
        )
        
        price_msg = f" (máx {max_price:.0f}€)" if max_price else ""
        brand_msg = f" | Marca: {brand}" if brand else ""
        
        mensaje = (
            f"✅ **Alerta creada**{price_msg}\n\n"
            f"📦 *{query[:50]}*{brand_msg}\n\n"
            f"🔔 Te aviso cuando haya novedades"
        )
        
        reply_markup = InlineKeyboardMarkup(MenuManager.get_menu_principal('es'))
        
        if update.callback_query:
            await update.callback_query.edit_message_text(mensaje, parse_mode='Markdown', reply_markup=reply_markup)
        else:
            await update.message.reply_text(mensaje, parse_mode='Markdown', reply_markup=reply_markup)
            
    except Exception as e:
        logger.error(f"Error creando alerta: {e}")
        error_msg = "❌ Error al crear alerta"
        if update.callback_query:
            await update.callback_query.edit_message_text(error_msg, reply_markup=reply_markup)
        else:
            await update.message.reply_text(error_msg, reply_markup=reply_markup)
    
    context.user_data.clear()
    return ConversationHandler.END


async def cmd_alerta(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Comando /alerta - Crea alerta de precio"""
    await update.message.reply_text(
        "🔔 **Nueva Alerta**\n\n"
        "Escribe qué buscas (puedes añadir precio máx):\n"
        "Ej: `Nike Air Force max 80`",
        parse_mode='Markdown'
    )
    return ALERTA_QUERY
