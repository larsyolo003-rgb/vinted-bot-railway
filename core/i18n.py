"""
Internazionalizzazione (i18n) - Vinted Vendi Pro (Visione + Scraping Vinted)
==========================================================================
Interfaccia in italiano con flusso basato su foto, visione IA e scraping di mercato.
"""

from telegram import InlineKeyboardButton
from telegram.ext import ContextTypes

IDIOMAS = {'it': 'Italiano'}

TEXTOS = {
    'it': {
        'bienvenida': (
            "💎 *VINTED · VENDI PRO*\n"
            "━━━━━━━━━━━━━━━━━━━━━━\n"
            "Ciao 👋 Ti aiuto a creare l'annuncio perfetto\n"
            "per vendere velocemente su Vinted.\n\n"
            "📸 Invia una foto del prodotto: l'IA analizzerà\n"
            "l'immagine, cercherà articoli simili su Vinted,\n"
            "calcolerà il profitto ideale e scriverà\n"
            "l'annuncio perfetto per te!\n\n"
            "Pronto a guadagnare? 🚀"
        ),
        'mensajes': {
            'cancelado': (
                "❌ *Operazione annullata.*\n"
                "Torno al menu principale..."
            ),
            'error': '⚠️ *Errore imprevisto.* Riprova.',

            # ── PASSO 1: Invio Foto ──
            'esperando_foto': (
                "📸 *PASSO 1 di 3 — Invia la Foto*\n"
                "━━━━━━━━━━━━━━━━━━━━━━\n"
                "Invia una foto nitida e frontale del prodotto.\n\n"
                "💡 _L'IA analizzerà l'immagine per identificare marca, modello e condizioni!_"
            ),
            'procesando': (
                "🤖 *ANALISI DELL'IMMAGINE CON IA...*\n"
                "Stiamo identificando il tuo prodotto. Un momento!\n"
                "`[▒▒▒▒▒▒░░░░] 60%`"
            ),
            'confirmar_id': (
                "🔍 *IL PRODOTTO È QUESTO?*\n"
                "━━━━━━━━━━━━━━━━━━━━━━\n"
                "• 🏷️ **Marca:** {brand}\n"
                "• 📦 **Modello:** {model}\n"
                "• ⭐ **Condizione stimata:** {condition}\n"
                "• 🎨 **Colore:** {color}\n"
                "• 📐 **Taglia stimata:** {size}\n\n"
                "I dati identificati sono corretti?"
            ),

            # ── PASSO 2: Costo di Acquisto ──
            'esperando_precio': (
                "💶 *PASSO 2 di 3 — Costo di Acquisto*\n"
                "━━━━━━━━━━━━━━━━━━━━━━\n"
                "✏️ A che prezzo hai *acquistato* questo articolo?\n\n"
                "Scrivi solo il numero in euro (es: `12` o `25.90`).\n\n"
                "💡 _Lo useremo per confrontarlo con il mercato reale di Vinted e calcolare il tuo profitto garantito!_\n"
                "_(Premi Salta se non ricordi il costo o è un regalo)_"
            ),

            # ── PASSO 3: Scraping e Analisi ──
            'analizando_mercado': (
                "📊 *ANALISI DI MERCATO SU VINTED...*\n"
                "Stiamo cercando prodotti simili ed analizzando i prezzi attuali di mercato su Vinted Italia.\n\n"
                "`[▒▒▒▒▒▒▒▒▒░] 90%`"
            ),
            'generando': (
                "🤖 *STO GENERANDO LA DESCRIZIONE CON L'IA...*\n"
                "Un attimo di pazienza, stiamo scrivendo l'annuncio perfetto!\n\n"
                "`[▒▒▒▒▒▒▒▒▒▒] 100%`"
            ),

            # ── Risultato ──
            'resultado_header': (
                "✅ *ANALISI PROFITTO E ANNUNCIO PRONTI!*\n"
                "━━━━━━━━━━━━━━━━━━━━━━\n"
            ),
            'resultado_footer': (
                "\n━━━━━━━━━━━━━━━━━━━━━━\n"
                "📲 *Copia la descrizione qui sopra e incollala su Vinted.*\n"
                "Metti in vendita al prezzo consigliato per battere la concorrenza! 🚀"
            ),
        },

        'botones': {
            # Menu principale
            'vender':       '🛍️ Crea Annuncio',
            'ayuda':        '❓ Come funziona',
            'config':       '⚙️ Impostazioni',

            # Scelte
            'si_correcto':      '✅ Sì, è corretto',
            'no_reintentar':    '🔄 No, scatta altra foto',
            'omitir_precio':    '⏭️ Salta',
            'cancelar':         '❌ Annulla',
            'volver':           '⬅️ Torna al menu',
            'nuevo_anuncio':    '🔄 Crea un altro annuncio',
            'finalizar':        '✅ Fine',
        }
    }
}


class LanguageManager:
    @staticmethod
    def get_idioma(context: ContextTypes.DEFAULT_TYPE) -> str:
        return 'it'


class MenuManager:

    @staticmethod
    def get_menu_principal(idioma: str = 'it'):
        b = TEXTOS[idioma]['botones']
        return [
            [InlineKeyboardButton(b['vender'],  callback_data="menu_vender")],
            [InlineKeyboardButton(b['ayuda'],   callback_data="menu_help")],
            [InlineKeyboardButton(b['config'],  callback_data="menu_config")],
        ]

    @staticmethod
    def get_menu_confirmar_id(idioma: str = 'it'):
        b = TEXTOS[idioma]['botones']
        return [
            [InlineKeyboardButton(b['si_correcto'],    callback_data="confirm_ok")],
            [
                InlineKeyboardButton("🏷️ Brand", callback_data="edit_brand"),
                InlineKeyboardButton("📦 Modello", callback_data="edit_model")
            ],
            [
                InlineKeyboardButton("📐 Taglia", callback_data="edit_size"),
                InlineKeyboardButton("⭐ Condizione", callback_data="edit_condition")
            ],
            [InlineKeyboardButton("🎨 Colore", callback_data="edit_color")],
            [
                InlineKeyboardButton(b['no_reintentar'],  callback_data="menu_vender"),
                InlineKeyboardButton(b['cancelar'],       callback_data="cancel_action")
            ]
        ]

    @staticmethod
    def get_menu_precio(idioma: str = 'it'):
        b = TEXTOS[idioma]['botones']
        return [
            [InlineKeyboardButton(b['omitir_precio'], callback_data="skip_precio")],
            [InlineKeyboardButton(b['cancelar'],      callback_data="cancel_action")],
        ]

    @staticmethod
    def get_menu_final(idioma: str = 'it'):
        b = TEXTOS[idioma]['botones']
        return [
            [InlineKeyboardButton(b['nuevo_anuncio'], callback_data="menu_vender")],
            [InlineKeyboardButton(b['volver'],        callback_data="back_to_menu")],
        ]

    @staticmethod
    def get_menu_config(idioma: str = 'it'):
        b = TEXTOS[idioma]['botones']
        return [
            [InlineKeyboardButton(b['volver'], callback_data="back_to_menu")]
        ]

    @staticmethod
    def get_boton_cancelar(idioma: str = 'it'):
        b = TEXTOS[idioma]['botones']
        return [
            [InlineKeyboardButton(b['cancelar'], callback_data="cancel_action")]
        ]


# ── Stati della conversazione ────────────────────────────────────────────────
PHOTO, CONFIRM_ID, PURCHASE_PRICE, EDIT_FIELD = range(4)
