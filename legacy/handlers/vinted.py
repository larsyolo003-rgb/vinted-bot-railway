"""
Handlers Vinted
===============
Handlers para búsqueda y análisis de precios.
Cada flujo limpia context.user_data al finalizar.
"""

import asyncio
from telegram import Update, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler
from core.config import logger, safe_monitor, SAFE_MODE
from core.i18n import MenuManager, BUSCAR_QUERY, PRECIO_QUERY
from vinted_service import vinted_service
from seller_scoring import scoring_engine


async def buscar_query_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Procesa búsqueda de productos con timeout"""
    query = update.message.text
    user_id = update.effective_user.id
    
    if SAFE_MODE and not safe_monitor.can_make_vinted_call():
        context.user_data.clear()
        await update.message.reply_text(
            "🛡️ Límite alcanzado. Intenta en 1 hora.",
            reply_markup=InlineKeyboardMarkup(MenuManager.get_menu_principal('es'))
        )
        return ConversationHandler.END
    
    # Verificar que el servicio está disponible
    if not vinted_service.is_available():
        context.user_data.clear()
        await update.message.reply_text(
            "❌ Servicio Vinted no disponible. Intenta más tarde.",
            reply_markup=InlineKeyboardMarkup(MenuManager.get_menu_principal('es'))
        )
        return ConversationHandler.END
    
    await update.message.reply_text(f"🔍 Buscando: *{query}*...", parse_mode='Markdown')
    
    try:
        # Ejecutar búsqueda con timeout de 15 segundos
        items = await asyncio.wait_for(
            asyncio.to_thread(vinted_service.search_items, query, limit=5),
            timeout=15.0
        )
        safe_monitor.register_vinted_call()
        
        if not items:
            context.user_data.clear()
            await update.message.reply_text(
                "❌ No encontrado. Intenta con otro término.",
                reply_markup=InlineKeyboardMarkup(MenuManager.get_menu_principal('es'))
            )
            return ConversationHandler.END
        
        mensaje = f"✅ *{len(items)} resultados*\n\n"
        
        for i, item in enumerate(items[:5], 1):
            vendedor_line = f"⭐ {item.seller_rating:.1f}/5" if item.seller_rating > 0 else "⭐ Sin rating"
            
            mensaje += (
                f"{i}. *{item.title[:35]}*\n"
                f"💰 {item.price:.0f}€ | {vendedor_line}\n"
                f"🔗 [Ver]({item.url})\n\n"
            )
        
        context.user_data.clear()
        await update.message.reply_text(
            mensaje,
            parse_mode='Markdown',
            disable_web_page_preview=True,
            reply_markup=InlineKeyboardMarkup(MenuManager.get_menu_principal('es'))
        )
        
    except asyncio.TimeoutError:
        logger.warning(f"Timeout en búsqueda: {query}")
        context.user_data.clear()
        await update.message.reply_text(
            "⏱️ Búsqueda tardó demasiado. Vinted puede estar lento. Intenta de nuevo.",
            reply_markup=InlineKeyboardMarkup(MenuManager.get_menu_principal('es'))
        )
    except Exception as e:
        logger.error(f"Error búsqueda: {e}")
        context.user_data.clear()
        await update.message.reply_text(
            "❌ Error en la búsqueda. Intenta más tarde.",
            reply_markup=InlineKeyboardMarkup(MenuManager.get_menu_principal('es'))
        )
    
    return ConversationHandler.END


async def precio_query_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Procesa análisis de precios con timeout"""
    query = update.message.text
    user_id = update.effective_user.id
    
    if SAFE_MODE and not safe_monitor.can_make_vinted_call():
        context.user_data.clear()
        await update.message.reply_text(
            "🛡️ Límite alcanzado",
            reply_markup=InlineKeyboardMarkup(MenuManager.get_menu_principal('es'))
        )
        return ConversationHandler.END
    
    if not vinted_service.is_available():
        context.user_data.clear()
        await update.message.reply_text(
            "❌ Servicio no disponible",
            reply_markup=InlineKeyboardMarkup(MenuManager.get_menu_principal('es'))
        )
        return ConversationHandler.END
    
    await update.message.reply_text(f"📊 Analizando: *{query}*...", parse_mode='Markdown')
    
    try:
        # Ejecutar análisis con timeout
        analysis = await asyncio.wait_for(
            asyncio.to_thread(vinted_service.analyze_prices, query, limit=30),
            timeout=20.0
        )
        safe_monitor.register_vinted_call()
        
        if not analysis:
            context.user_data.clear()
            await update.message.reply_text(
                "❌ Sin datos suficientes",
                reply_markup=InlineKeyboardMarkup(MenuManager.get_menu_principal('es'))
            )
            return ConversationHandler.END
        
        mensaje = (
            f"📊 **{query}**\n\n"
            f"💵 Rango: {analysis.price_range}\n"
            f"📈 Promedio: {analysis.avg_price:.0f}€\n"
            f"📊 Mediana: {analysis.median_price:.0f}€\n"
            f"📦 {analysis.count} artículos"
        )
        
        context.user_data.clear()
        await update.message.reply_text(
            mensaje,
            parse_mode='Markdown',
            reply_markup=InlineKeyboardMarkup(MenuManager.get_menu_principal('es'))
        )
        
    except asyncio.TimeoutError:
        logger.warning(f"Timeout en precio: {query}")
        context.user_data.clear()
        await update.message.reply_text(
            "⏱️ Análisis tardó demasiado. Intenta de nuevo.",
            reply_markup=InlineKeyboardMarkup(MenuManager.get_menu_principal('es'))
        )
    except Exception as e:
        logger.error(f"Error precio: {e}")
        context.user_data.clear()
        await update.message.reply_text(
            "❌ Error en el análisis",
            reply_markup=InlineKeyboardMarkup(MenuManager.get_menu_principal('es'))
        )
    
    return ConversationHandler.END
