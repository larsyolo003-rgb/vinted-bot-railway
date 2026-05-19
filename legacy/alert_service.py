"""
Sistema de Alertas Automáticas para Vinted
Persistencia SQLite + APScheduler
"""

import sqlite3
import logging
from datetime import datetime
from typing import List, Optional
from dataclasses import dataclass
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

logger = logging.getLogger(__name__)

@dataclass
class Alert:
    id: int
    user_id: int
    query: str
    max_price: Optional[float]
    brand: Optional[str]
    created_at: datetime
    last_check: Optional[datetime]
    active: bool

class AlertDatabase:
    def __init__(self, db_path: str = "alerts.db"):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    query TEXT NOT NULL,
                    max_price REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_check TIMESTAMP,
                    active BOOLEAN DEFAULT 1
                )
            """)
            
            # Migración: Verificar si existe la columna brand
            cursor.execute("PRAGMA table_info(alerts)")
            columns = [column[1] for column in cursor.fetchall()]
            if 'brand' not in columns:
                logger.info("MIGRACIÓN: Añadiendo columna 'brand' a la tabla alerts")
                cursor.execute("ALTER TABLE alerts ADD COLUMN brand TEXT")
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sent_notifications (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    alert_id INTEGER NOT NULL,
                    item_id TEXT NOT NULL,
                    sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.commit()
    
    def create_alert(self, user_id: int, query: str, max_price: float = None, brand: str = None) -> int:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO alerts (user_id, query, max_price, brand)
                VALUES (?, ?, ?, ?)
            """, (user_id, query, max_price, brand))
            conn.commit()
            return cursor.lastrowid
    
    def get_active_alerts(self) -> List[Alert]:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM alerts WHERE active = 1")
            return [Alert(**dict(row)) for row in cursor.fetchall()]
    
    def was_item_notified(self, alert_id: int, item_id: str) -> bool:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT 1 FROM sent_notifications WHERE alert_id = ? AND item_id = ?
            """, (alert_id, item_id))
            return cursor.fetchone() is not None
    
    def record_notification(self, alert_id: int, item_id: str):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO sent_notifications (alert_id, item_id) VALUES (?, ?)
            """, (alert_id, item_id))
            conn.commit()
    
    def update_last_check(self, alert_id: int):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE alerts SET last_check = CURRENT_TIMESTAMP WHERE id = ?
            """, (alert_id,))
            conn.commit()


class AlertService:
    def __init__(self, vinted_service, telegram_bot, db_path: str = "alerts.db"):
        self.vinted_service = vinted_service
        self.telegram_bot = telegram_bot
        self.db = AlertDatabase(db_path)
        self.scheduler = AsyncIOScheduler()
        self.price_threshold = 0.85
        self.max_notifications_per_day = 5
        self.notification_counts = {}
        logger.info("AlertService inicializado")
    
    def start(self):
        self.scheduler.add_job(
            self._check_all_alerts,
            trigger=IntervalTrigger(minutes=60),
            id='check_alerts',
            replace_existing=True
        )
        self.scheduler.start()
        logger.info("Scheduler iniciado (cada 60min)")
    
    def stop(self):
        self.scheduler.shutdown()
    
    async def _check_all_alerts(self):
        alerts = self.db.get_active_alerts()
        logger.info(f"Revisando {len(alerts)} alertas")
        
        for alert in alerts:
            try:
                await self._process_alert(alert)
            except Exception as e:
                logger.error(f"Error alerta {alert.id}: {e}")
    
    async def _process_alert(self, alert: Alert):
        items = self.vinted_service.search_items(query=alert.query, brand=alert.brand, limit=20)
        if not items or len(items) < 3:
            return
        
        prices = [item.price for item in items]
        avg_price = sum(prices) / len(prices)
        sorted_prices = sorted(prices)
        median_price = sorted_prices[len(sorted_prices) // 2]
        
        # Anti-spam: límite diario por usuario
        today = datetime.now().date()
        user_key = (alert.user_id, today)
        daily_count = self.notification_counts.get(user_key, 0)
        
        if daily_count >= self.max_notifications_per_day:
            return
        
        for item in items:
            if alert.max_price and item.price > alert.max_price:
                continue
            if self.db.was_item_notified(alert.id, str(item.id)):
                continue
            
            price_vs_avg = item.price / avg_price if avg_price > 0 else 1
            price_vs_median = item.price / median_price if median_price > 0 else 1
            
            if price_vs_avg <= self.price_threshold or price_vs_median <= self.price_threshold:
                await self._send_notification(alert, item, avg_price, median_price, price_vs_avg, price_vs_median)
                self.db.record_notification(alert.id, str(item.id))
                self.notification_counts[user_key] = daily_count + 1
                daily_count += 1
                
                if daily_count >= self.max_notifications_per_day:
                    break
        
        self.db.update_last_check(alert.id)
    
    async def _send_notification(self, alert, item, avg_price, median_price, ratio_avg, ratio_median):
        """Notificación con múltiples fotos si están disponibles"""
        from telegram import InputMediaPhoto
        
        savings = int((1 - min(ratio_avg, ratio_median)) * 100)
        brand_tag = f"🏷️ *Marca:* {item.brand}\n" if item.brand else ""
        desc = f"\n\n📝 _{item.description[:150]}..._" if hasattr(item, 'description') and item.description else ""
        
        message = (
            f"🔔 **{item.title[:60]}**\n\n"
            f"{brand_tag}"
            f"💰 **Precio:** {item.price:.0f}€ (ahorro ~{savings}%)\n"
            f"📏 *Talla:* {item.size} | ✨ *Estado:* {item.condition}"
            f"{desc}\n\n"
            f"🔗 [Ver en Vinted]({item.url})"
        )
        
        try:
            # Si hay múltiples fotos, enviar como grupo (máximo 10 por limitación de Telegram)
            if hasattr(item, 'photo_urls') and len(item.photo_urls) > 1:
                media = []
                for i, url in enumerate(item.photo_urls[:10]):
                    if i == 0:
                        # La primera foto lleva el caption y el parse_mode
                        media.append(InputMediaPhoto(media=url, caption=message, parse_mode='Markdown'))
                    else:
                        media.append(InputMediaPhoto(media=url))
                
                await self.telegram_bot.send_media_group(
                    chat_id=alert.user_id,
                    media=media
                )
            else:
                # Fallback a mensaje simple con preview si solo hay una foto o falla photo_urls
                await self.telegram_bot.send_message(
                    chat_id=alert.user_id,
                    text=message,
                    parse_mode='Markdown',
                    disable_web_page_preview=False
                )
            
            logger.info(f"Notificación enviada: {alert.user_id} - {item.id}")
        except Exception as e:
            logger.error(f"Error enviando notificación: {e}")
    
    def create_alert(self, user_id: int, query: str, max_price: float = None, brand: str = None) -> int:
        return self.db.create_alert(user_id, query, max_price, brand)
