"""
Handler de Venta - Flujo Basado en Fotos (Vision IA + Vinted Scraping)
====================================================================
Pasos: Foto → Visión IA (Confirmación) → Costo de Compra → Búsqueda Vinted e IA de Profit → Reporte Final
"""

import os
import logging
from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ContextTypes, ConversationHandler

from core.config import logger
from core.i18n import (
    PHOTO, CONFIRM_ID, PURCHASE_PRICE, EDIT_FIELD,
    MenuManager, TEXTOS, LanguageManager
)
from ai_service import ai_service
from vinted_service import vinted_service


# ─────────────────────────────────────────────────────────────────────────────
# PASO 0 – Inicio (Pide foto)
# ─────────────────────────────────────────────────────────────────────────────

async def start_vender(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Inicia el flujo: pregunta por la foto del producto."""
    context.user_data.clear()
    idioma = LanguageManager.get_idioma(context)

    texto = TEXTOS[idioma]['mensajes']['esperando_foto']
    markup = InlineKeyboardMarkup(MenuManager.get_boton_cancelar(idioma))

    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(
            texto, parse_mode='Markdown', reply_markup=markup
        )
    else:
        await update.message.reply_text(
            texto, parse_mode='Markdown', reply_markup=markup
        )

    return PHOTO


# ─────────────────────────────────────────────────────────────────────────────
# PASO 1 – Procesar Foto y Visión IA
# ─────────────────────────────────────────────────────────────────────────────

async def photo_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Recibe la foto, la procesa mediante visión IA y pide confirmación de datos."""
    user_id = update.effective_user.id
    idioma = LanguageManager.get_idioma(context)
    
    # Obtener el archivo de foto de mayor resolución
    photo_file = await update.message.photo[-1].get_file()
    
    # Crear directorio temporal si no existe
    temp_dir = "temp_photos"
    os.makedirs(temp_dir, exist_ok=True)
    
    file_path = os.path.join(temp_dir, f"{user_id}_{photo_file.file_id}.jpg")
    await photo_file.download_to_drive(file_path)
    
    processing_msg = await update.message.reply_text(
        TEXTOS[idioma]['mensajes']['procesando'],
        parse_mode='Markdown'
    )
    
    # ── 1. ANÁLISIS DE IMAGEN CON VISION GPT-4o ──
    product_info = ai_service.analyze_product_image(file_path)
    
    if not product_info or not product_info.get('brand'):
        await processing_msg.edit_text(
            "❌ *Impossibile identificare il prodotto.*\n\n"
            "Per favore, prova a inviare una foto più nitida, con una buona illuminazione ed inquadratura frontale.",
            reply_markup=InlineKeyboardMarkup(MenuManager.get_menu_principal(idioma))
        )
        if os.path.exists(file_path): 
            try: os.remove(file_path)
            except: pass
        return ConversationHandler.END
    
    # Guardar en contexto
    context.user_data['product_info'] = product_info
    context.user_data['image_path'] = file_path
    
    # Mostrar confirmación al usuario
    await _mostrar_confirmacion(update, context, processing_msg)
    return CONFIRM_ID


# Helper para mostrar confirmación con botones
async def _mostrar_confirmacion(update: Update, context: ContextTypes.DEFAULT_TYPE, message_to_edit=None):
    """Muestra el mensaje de confirmación con botones de edición."""
    idioma = LanguageManager.get_idioma(context)
    product_info = context.user_data['product_info']
    
    brand = product_info.get('brand', 'Senza marca').upper()
    model = product_info.get('model', 'Articolo')
    condition = product_info.get('condition', 'Buone condizioni')
    color = product_info.get('color', 'Vari')
    size = product_info.get('estimated_size', 'Unica')
    
    text = TEXTOS[idioma]['mensajes']['confirmar_id'].format(
        brand=brand,
        model=model,
        condition=condition,
        color=color,
        size=size
    )
    
    markup = InlineKeyboardMarkup(MenuManager.get_menu_confirmar_id(idioma))
    
    if message_to_edit:
        await message_to_edit.edit_text(text, parse_mode='Markdown', reply_markup=markup)
    elif update.callback_query:
        await update.callback_query.edit_message_text(text, parse_mode='Markdown', reply_markup=markup)
    else:
        await update.message.reply_text(text, parse_mode='Markdown', reply_markup=markup)


# ─────────────────────────────────────────────────────────────────────────────
# PASO 2 – Confirmación de los Datos de la Imagen
# ─────────────────────────────────────────────────────────────────────────────

async def confirm_id_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Maneja la respuesta del botón de confirmación y opciones de edición."""
    query = update.callback_query
    await query.answer()
    idioma = LanguageManager.get_idioma(context)
    
    data = query.data
    
    if data == "confirm_ok":
        # Datos correctos -> Pedir Costo de Compra
        await query.edit_message_text(
            TEXTOS[idioma]['mensajes']['esperando_precio'],
            parse_mode='Markdown',
            reply_markup=InlineKeyboardMarkup(MenuManager.get_menu_precio(idioma))
        )
        return PURCHASE_PRICE
        
    elif data == "menu_vender":
        # Datos erróneos -> Borrar foto y volver a empezar
        image_path = context.user_data.get('image_path')
        if image_path and os.path.exists(image_path):
            try: os.remove(image_path)
            except: pass
        context.user_data.clear()
        
        await query.edit_message_text(
            TEXTOS[idioma]['mensajes']['esperando_foto'],
            parse_mode='Markdown',
            reply_markup=InlineKeyboardMarkup(MenuManager.get_boton_cancelar(idioma))
        )
        return PHOTO
        
    elif data in ["edit_brand", "edit_model", "edit_color"]:
        field_map = {
            "edit_brand": ("brand", "la Marca (es: Nike, Adidas...)"),
            "edit_model": ("model", "il Modello o Tipo (es: Felpa, Sneakers...)"),
            "edit_color": ("color", "il Colore principale")
        }
        field, description = field_map[data]
        context.user_data['edit_field'] = field
        
        await query.edit_message_text(
            f"✍️ *Inserisci il nuovo valore per {description}:*\n\n"
            f"_(Scrivilo nella chat e invialo come messaggio normale)_",
            parse_mode='Markdown',
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("⬅️ Annulla", callback_data="cancel_edit")]
            ])
        )
        return EDIT_FIELD
        
    elif data == "edit_size":
        context.user_data['edit_field'] = 'estimated_size'
        
        # Mostrar botones rápidos de tallas y permitir escribir
        markup = InlineKeyboardMarkup([
            [
                InlineKeyboardButton("XS", callback_data="set_size_XS"),
                InlineKeyboardButton("S", callback_data="set_size_S"),
                InlineKeyboardButton("M", callback_data="set_size_M")
            ],
            [
                InlineKeyboardButton("L", callback_data="set_size_L"),
                InlineKeyboardButton("XL", callback_data="set_size_XL"),
                InlineKeyboardButton("XXL", callback_data="set_size_XXL")
            ],
            [
                InlineKeyboardButton("Taglia Unica", callback_data="set_size_Unica")
            ],
            [
                InlineKeyboardButton("⬅️ Annulla", callback_data="cancel_edit")
            ]
        ])
        
        await query.edit_message_text(
            "📐 *Seleziona la taglia o inserisci il valore digitandolo direttamente nella chat:*",
            parse_mode='Markdown',
            reply_markup=markup
        )
        return EDIT_FIELD
        
    elif data == "edit_condition":
        context.user_data['edit_field'] = 'condition'
        
        # Mostrar opciones de condiciones
        markup = InlineKeyboardMarkup([
            [InlineKeyboardButton("🏷️ Nuovo con cartellino", callback_data="set_cond_Nuovo con cartellino")],
            [InlineKeyboardButton("✨ Come nuovo", callback_data="set_cond_Come nuovo")],
            [InlineKeyboardButton("👍 Ottime condizioni", callback_data="set_cond_Ottime condizioni")],
            [InlineKeyboardButton("👌 Buone condizioni", callback_data="set_cond_Buone condizioni")],
            [InlineKeyboardButton("⬅️ Annulla", callback_data="cancel_edit")]
        ])
        
        await query.edit_message_text(
            "⭐ *Seleziona le condizioni del prodotto:*",
            parse_mode='Markdown',
            reply_markup=markup
        )
        return EDIT_FIELD


# ─────────────────────────────────────────────────────────────────────────────
# NUEVO PASO – Edición de Campos Manuales
# ─────────────────────────────────────────────────────────────────────────────

async def edit_text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Maneja el texto libre introducido para modificar un campo."""
    new_value = update.message.text.strip()
    field = context.user_data.get('edit_field')
    
    if field and 'product_info' in context.user_data:
        context.user_data['product_info'][field] = new_value
        if field == 'model':
            # Actualizar keywords para mejorar el scraping con el nuevo modelo
            context.user_data['product_info']['keywords'] = [new_value]
            
    context.user_data.pop('edit_field', None)
    await _mostrar_confirmacion(update, context)
    return CONFIRM_ID


async def edit_callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Maneja las selecciones rápidas por botón en el estado de edición."""
    query = update.callback_query
    await query.answer()
    
    data = query.data
    
    if data == "cancel_edit":
        context.user_data.pop('edit_field', None)
        await _mostrar_confirmacion(update, context)
        return CONFIRM_ID
        
    elif data.startswith("set_size_"):
        size_value = data.replace("set_size_", "")
        if 'product_info' in context.user_data:
            context.user_data['product_info']['estimated_size'] = size_value
        context.user_data.pop('edit_field', None)
        await _mostrar_confirmacion(update, context)
        return CONFIRM_ID
        
    elif data.startswith("set_cond_"):
        cond_value = data.replace("set_cond_", "")
        if 'product_info' in context.user_data:
            context.user_data['product_info']['condition'] = cond_value
        context.user_data.pop('edit_field', None)
        await _mostrar_confirmacion(update, context)
        return CONFIRM_ID
        
    return CONFIRM_ID


# ─────────────────────────────────────────────────────────────────────────────
# PASO 3 – Costo de Compra (Texto o Skip)
# ─────────────────────────────────────────────────────────────────────────────

async def precio_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Guarda el precio de compra y procede al análisis final."""
    text = update.message.text.strip()
    try:
        clean = "".join(c for c in text if c.isdigit() or c in '.,')
        context.user_data['precio_compra'] = float(clean.replace(',', '.'))
    except (ValueError, IndexError):
        context.user_data['precio_compra'] = None

    return await _generar_descripcion(update, context)


async def skip_precio(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Omite el precio de compra y procede al análisis final."""
    query = update.callback_query
    if query:
        await query.answer()
    context.user_data['precio_compra'] = None
    return await _generar_descripcion(update, context)


# ─────────────────────────────────────────────────────────────────────────────
# GENERACIÓN FINAL – SCRAPING VINTED + IA DE PROFIT
# ─────────────────────────────────────────────────────────────────────────────

async def _generar_descripcion(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Realiza la búsqueda real en Vinted, cruza con IA y muestra reporte premium."""
    ud = context.user_data
    idioma = LanguageManager.get_idioma(context)

    # Mostrar "Analizando mercado..."
    msg_generando = TEXTOS[idioma]['mensajes']['analizando_mercado']
    if update.callback_query:
        msg = await update.callback_query.edit_message_text(
            msg_generando, parse_mode='Markdown'
        )
    else:
        msg = await update.message.reply_text(
            msg_generando, parse_mode='Markdown'
        )

    product_info_vis = ud.get('product_info', {})
    precio_compra = ud.get('precio_compra')

    brand = product_info_vis.get('brand', 'Senza marca')
    model = product_info_vis.get('model', 'Articolo')
    keywords = product_info_vis.get('keywords', [model])
    
    # ── 1. BUSCAR EN VINTED REAL Y ANALIZAR PRECIOS ──
    search_query = " ".join(keywords)
    logger.info(f"Buscando en Vinted para análisis de precios: query='{search_query}', brand='{brand}'")
    
    analysis = vinted_service.analyze_prices(search_query, brand=brand)
    
    market_prices = None
    if analysis:
        market_prices = {
            'min_price': analysis.min_price,
            'max_price': analysis.max_price,
            'avg_price': analysis.avg_price,
            'median_price': analysis.median_price,
        }

    # Cambiar mensaje de carga a "sto generando la descrizione con l'IA..."
    await msg.edit_text(
        TEXTOS[idioma]['mensajes']['generando'],
        parse_mode='Markdown'
    )

    product_info = {
        'categoria':  'Abbigliamento', # Categoría por defecto
        'marca':      brand,
        'model':      model,
        'talla':      product_info_vis.get('estimated_size', 'Unica'),
        'condicion':  product_info_vis.get('condition', 'Buone condizioni'),
        'color':      product_info_vis.get('color', 'Vari'),
        'precio_compra': precio_compra,
    }

    # Llamada integral a la IA pasándole precios de Vinted reales detectados
    res_ai = ai_service.generate_description_and_profit(product_info, market_prices)
    descripcion = res_ai['descripcion']
    precio_sugerito = res_ai['precio_sugerito']
    consejo = res_ai['consejo']

    # ── 2. DESGLOSE DE ANÁLISIS DE MERCADO (VINTED REAL) ──
    vinted_stats_text = ""
    if analysis:
        vinted_stats_text = (
            f"📊 *ANALISI DI MERCATO REALE (VINTED ITA):*\n"
            f"• Prezzo Medio Rilevato: `{analysis.avg_price:.2f}€`\n"
            f"• Punto di Equilibrio (Mediana): `{analysis.median_price:.2f}€`\n"
            f"• Rango Prezzi Simili: `{analysis.min_price:.2f}€ - {analysis.max_price:.2f}€`\n"
            f"• Articoli Simili Analizzati: `{analysis.count}`\n\n"
        )
    else:
        vinted_stats_text = (
            f"📊 *ANALISI DI MERCATO REALE (VINTED ITA):*\n"
            f"⚠️ _Nessun articolo simile trovato sul web (Prezzo stimato su database interno IA)_\n\n"
        )

    # ── 3. DESGLOSE DE BENEFICIOS (PROFIT) ──
    profit_texto = ""
    if precio_compra is not None and precio_compra > 0:
        profitto = precio_sugerito - precio_compra
        percentuale = (profitto / precio_compra) * 100
        profit_texto = (
            f"💸 *ANALISI PROFITTO:*\n"
            f"• Costo di Acquisto: `{precio_compra:.2f}€`\n"
            f"• Prezzo Consigliato di Vendita: `{precio_sugerito:.2f}€`\n"
            f"• **Guadagno Netto Stimato:** `+{profitto:.2f}€` (*{percentuale:.0f}%* di profitto)\n\n"
        )
    else:
        profit_texto = (
            f"💸 *ANALISI PROFITTO:*\n"
            f"• Prezzo Consigliato di Vendita: `{precio_sugerito:.2f}€`\n"
            f"• ⚠️ _Costo di acquisto non inserito, stima del profitto non calcolabile._\n\n"
        )

    resumen = (
        f"📦 *Dati Annuncio (Identificati con Vision IA):*\n"
        f"• Brand: {product_info['marca']}\n"
        f"• Articolo: {product_info['model']}\n"
        f"• Taglia: {product_info['talla']}\n"
        f"• Condizione: {product_info['condicion']}\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"{vinted_stats_text}"
        f"{profit_texto}"
        f"💡 *Consiglio Strategico dell'IA:*\n"
        f"_{consejo}_\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"📝 *DESCRIZIONE PRONTA DA COPIARE:*\n"
        f"```\n{descripcion}\n```"
    )

    header = TEXTOS[idioma]['mensajes']['resultado_header']
    footer = TEXTOS[idioma]['mensajes']['resultado_footer']
    full_msg = header + resumen + footer

    markup = InlineKeyboardMarkup(MenuManager.get_menu_final(idioma))

    try:
        await msg.edit_text(full_msg, parse_mode='Markdown', reply_markup=markup)
    except Exception as e:
        logger.error(f"Errore invio messaggio finale: {e}")
        await msg.edit_text(
            header + resumen,
            parse_mode='Markdown'
        )
        await update.effective_chat.send_message(
            footer, parse_mode='Markdown', reply_markup=markup
        )

    # Limpiar foto local
    image_path = ud.get('image_path')
    if image_path and os.path.exists(image_path):
        try: os.remove(image_path)
        except: pass

    context.user_data.clear()
    return ConversationHandler.END
