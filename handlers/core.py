"""
Handlers Core
=============
Comando /start, /cancel e callback generali del menu.
"""

from telegram import Update, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler
from core.i18n import LanguageManager, MenuManager, TEXTOS


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Comando /start — mostra il menu principale."""
    idioma = LanguageManager.get_idioma(context)
    await update.message.reply_text(
        TEXTOS[idioma]['bienvenida'],
        parse_mode='Markdown',
        reply_markup=InlineKeyboardMarkup(MenuManager.get_menu_principal(idioma))
    )


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Annulla qualsiasi operazione attiva e pulisce il contesto."""
    context.user_data.clear()
    idioma = LanguageManager.get_idioma(context)
    msg = TEXTOS[idioma]['mensajes']['cancelado']

    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(
            msg,
            parse_mode='Markdown',
            reply_markup=InlineKeyboardMarkup(MenuManager.get_menu_principal(idioma))
        )
    else:
        await update.message.reply_text(
            msg,
            parse_mode='Markdown',
            reply_markup=InlineKeyboardMarkup(MenuManager.get_menu_principal(idioma))
        )
    return ConversationHandler.END


async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Gestisce i callback generali (aiuto, impostazioni, torna al menu)."""
    query = update.callback_query
    await query.answer()
    data = query.data
    idioma = LanguageManager.get_idioma(context)

    if data == "menu_config":
        await query.edit_message_text(
            "⚙️ *IMPOSTAZIONI*\n"
            "━━━━━━━━━━━━━━━━━━━━━━\n"
            "• Lingua: Italiano 🇮🇹\n"
            "• Modalità: Vendi Pro 💎\n\n"
            "_Altre opzioni in arrivo..._",
            parse_mode='Markdown',
            reply_markup=InlineKeyboardMarkup(MenuManager.get_menu_config(idioma))
        )

    elif data == "menu_help":
        await query.edit_message_text(
            "❓ *COME FUNZIONA*\n"
            "━━━━━━━━━━━━━━━━━━━━━━\n"
            "1️⃣ Premi *Crea Annuncio*.\n"
            "2️⃣ Invia una *foto* chiara del prodotto.\n"
            "3️⃣ L'IA analizzerà l'immagine identificando marca e modello.\n"
            "4️⃣ Conferma i dati identificati.\n"
            "5️⃣ Indica quanto hai *pagato* il prodotto (opzionale).\n"
            "✅ L'IA analizza i prezzi reali su Vinted, calcola il prezzo ideale per farti guadagnare sempre e genera la descrizione premium!\n\n"
            "📲 _Copia il testo e vendi al prezzo consigliato su Vinted!_",
            parse_mode='Markdown',
            reply_markup=InlineKeyboardMarkup(MenuManager.get_menu_config(idioma))
        )

    elif data == "back_to_menu":
        context.user_data.clear()
        await query.edit_message_text(
            TEXTOS[idioma]['bienvenida'],
            parse_mode='Markdown',
            reply_markup=InlineKeyboardMarkup(MenuManager.get_menu_principal(idioma))
        )

    return None
