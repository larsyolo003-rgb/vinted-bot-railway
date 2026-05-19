"""
Internacionalización (i18n)
===========================
Gestión de idiomas y textos del bot.
"""

from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes


# Idiomas soportados
IDIOMAS = {
    'es': 'Español',
    'it': 'Italiano',
    'en': 'English'
}


# Textos traducidos
TEXTOS = {
    'es': {
        'bienvenida': "🔥 **VINTED BOT**\n\nBusca productos, compara precios y recibe alertas:",
        'mensajes': {
            'cancelado': '❌ Cancelado',
            'error': '❌ Error'
        }
    },
    'it': {
        'bienvenida': "🔥 **VINTED BOT**\n\nCerca prodotti, confronta prezzi e ricevi avvisi:",
        'mensajes': {
            'cancelado': '❌ Annullato',
            'error': '❌ Errore'
        }
    },
    'en': {
        'bienvenida': "🔥 **VINTED BOT**\n\nSearch products, compare prices and get alerts:",
        'mensajes': {
            'cancelado': '❌ Cancelled',
            'error': '❌ Error'
        }
    }
}


class LanguageManager:
    """Gestor de idiomas del bot"""
    
    @staticmethod
    def get_idioma(context: ContextTypes.DEFAULT_TYPE) -> str:
        """Obtiene el idioma del usuario desde el contexto"""
        user_id = context._user_id
        bot_data = context.bot_data
        
        if 'user_languages' not in bot_data:
            bot_data['user_languages'] = {}
        
        return bot_data['user_languages'].get(user_id, 'es')
    
    @staticmethod
    def set_idioma(context: ContextTypes.DEFAULT_TYPE, idioma: str):
        """Establece el idioma del usuario"""
        user_id = context._user_id
        bot_data = context.bot_data
        
        if 'user_languages' not in bot_data:
            bot_data['user_languages'] = {}
        
        bot_data['user_languages'][user_id] = idioma
    
    @staticmethod
    def get_texto(idioma: str, clave: str, subclave: str = None):
        """Obtiene texto traducido"""
        if subclave:
            return TEXTOS[idioma][clave][subclave]
        return TEXTOS[idioma][clave]


class MenuManager:
    """Gestor de menús y botones"""
    
    @staticmethod
    def get_menu_principal(idioma: str):
        """Menú principal - 5 acciones principales"""
        if idioma == 'es':
            return [
                [
                    InlineKeyboardButton("🔍 Buscar ofertas", callback_data="menu_buscar"),
                    InlineKeyboardButton("💰 Precio óptimo", callback_data="menu_precio")
                ],
                [
                    InlineKeyboardButton("🔔 Alertas automáticas", callback_data="menu_alertas"),
                    InlineKeyboardButton("👤 Analizar vendedor", callback_data="menu_vendedor")
                ],
                [
                    InlineKeyboardButton("⚙️ Configuración", callback_data="menu_config")
                ]
            ]
        elif idioma == 'it':
            return [
                [
                    InlineKeyboardButton("🔍 Cerca offerte", callback_data="menu_buscar"),
                    InlineKeyboardButton("💰 Prezzo ottimo", callback_data="menu_precio")
                ],
                [
                    InlineKeyboardButton("🔔 Avvisi automatici", callback_data="menu_alertas"),
                    InlineKeyboardButton("👤 Analizza venditore", callback_data="menu_vendedor")
                ],
                [
                    InlineKeyboardButton("⚙️ Impostazioni", callback_data="menu_config")
                ]
            ]
        else:
            return [
                [
                    InlineKeyboardButton("🔍 Search deals", callback_data="menu_buscar"),
                    InlineKeyboardButton("💰 Best price", callback_data="menu_precio")
                ],
                [
                    InlineKeyboardButton("🔔 Auto alerts", callback_data="menu_alertas"),
                    InlineKeyboardButton("👤 Analyze seller", callback_data="menu_vendedor")
                ],
                [
                    InlineKeyboardButton("⚙️ Settings", callback_data="menu_config")
                ]
            ]
    
    @staticmethod
    def get_menu_config(idioma: str):
        """Submenú configuración - Nivel 2"""
        if idioma == 'es':
            return [
                [InlineKeyboardButton("🌍 Cambiar idioma", callback_data="config_idioma")],
                [InlineKeyboardButton("⬅️ Volver", callback_data="back_to_menu")]
            ]
        elif idioma == 'it':
            return [
                [InlineKeyboardButton("🌍 Cambia lingua", callback_data="config_idioma")],
                [InlineKeyboardButton("⬅️ Indietro", callback_data="back_to_menu")]
            ]
        else:
            return [
                [InlineKeyboardButton("🌍 Change language", callback_data="config_idioma")],
                [InlineKeyboardButton("⬅️ Back", callback_data="back_to_menu")]
            ]
    
    @staticmethod
    def get_selector_idioma():
        """Selector de idioma"""
        return [
            [InlineKeyboardButton("🇪🇸 Español", callback_data="lang_es")],
            [InlineKeyboardButton("🇮🇹 Italiano", callback_data="lang_it")],
            [InlineKeyboardButton("🇬🇧 English", callback_data="lang_en")],
            [InlineKeyboardButton("⬅️ Volver", callback_data="back_to_menu")]
        ]
    
    @staticmethod
    def get_boton_volver(idioma: str):
        """Botón para volver al menú principal"""
        textos = {
            'es': "⬅️ Volver",
            'it': "⬅️ Indietro",
            'en': "⬅️ Back"
        }
        return [[InlineKeyboardButton(textos.get(idioma, textos['en']), callback_data="back_to_menu")]]


# Estados de conversación
BUSCAR_QUERY, PRECIO_QUERY, ALERTA_QUERY, VENDEDOR_QUERY = range(4)
BRAND_QUERY = 4
