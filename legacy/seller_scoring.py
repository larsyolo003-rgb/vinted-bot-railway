"""
Sistema de Scoring de Vendedores Vinted
========================================
Evalúa la confiabilidad de vendedores basado en múltiples señales.

Score: 0-100
Clasificación:
- 🟢 Confiable (70-100)
- 🟡 Neutral (40-69)
- 🔴 Riesgoso (0-39)
"""

import logging
from dataclasses import dataclass
from typing import Optional, List
from enum import Enum

logger = logging.getLogger(__name__)


class SellerTier(Enum):
    """Niveles de confiabilidad del vendedor"""
    CONFIABLE = "confiable"
    NEUTRAL = "neutral"
    RIESGOSO = "riesgoso"


@dataclass
class SellerScore:
    """Resultado del scoring de un vendedor"""
    username: str
    total_score: int  # 0-100
    tier: SellerTier
    emoji: str
    
    # Componentes del score
    rating_score: int
    reviews_score: int
    activity_score: int
    risk_penalty: int
    
    # Señales de riesgo detectadas
    risk_signals: List[str]
    
    # Recomendación
    recommendation: str


class SellerScoringEngine:
    """
    Motor de scoring para vendedores Vinted.
    
    Fórmula:
    - Rating (0-40 pts): Basado en estrellas (5⭐ = 40pts)
    - Reviews (0-30 pts): Más reviews = más confianza
    - Actividad (0-30 pts): Items publicados recientemente
    - Penalizaciones: Señales de riesgo restan puntos
    """
    
    # Umbrales de clasificación
    THRESHOLD_CONFIABLE = 70
    THRESHOLD_NEUTRAL = 40
    
    # Pesos de componentes
    WEIGHT_RATING = 40
    WEIGHT_REVIEWS = 30
    WEIGHT_ACTIVITY = 30
    
    # Umbrales de reviews
    REVIEWS_EXCELLENT = 100
    REVIEWS_GOOD = 20
    REVIEWS_MINIMAL = 5
    
    # Penalizaciones de riesgo
    PENALTY_NO_REVIEWS = 30
    PENALTY_LOW_RATING = 25
    PENALTY_FEW_REVIEWS = 15
    PENALTY_SUSPRICIOUS_PRICE = 20
    PENALTY_NEW_ACCOUNT = 10
    
    def __init__(self):
        logger.info("🏆 SellerScoringEngine inicializado")
    
    def calculate_score(
        self,
        username: str,
        rating: float,
        reviews_count: int,
        items_count: int = 0,
        account_age_days: Optional[int] = None,
        avg_price: Optional[float] = None,
        market_avg_price: Optional[float] = None
    ) -> SellerScore:
        """
        Calcula el score completo de un vendedor.
        
        Args:
            username: Nombre de usuario del vendedor
            rating: Rating de 0-5 estrellas
            reviews_count: Número de reviews recibidas
            items_count: Número de artículos publicados
            account_age_days: Días desde creación de la cuenta
            avg_price: Precio promedio de sus artículos
            market_avg_price: Precio promedio del mercado
            
        Returns:
            SellerScore con todos los detalles del análisis
        """
        risk_signals = []
        risk_penalty = 0
        
        # ═══════════════════════════════════════════════════════════════
        # 1. CALCULAR SCORE BASE
        # ═══════════════════════════════════════════════════════════════
        
        # Rating Score (0-40 pts)
        rating_score = self._calculate_rating_score(rating)
        
        # Reviews Score (0-30 pts)
        reviews_score = self._calculate_reviews_score(reviews_count)
        
        # Activity Score (0-30 pts)
        activity_score = self._calculate_activity_score(items_count)
        
        # ═══════════════════════════════════════════════════════════════
        # 2. DETECTAR SEÑALES DE RIESGO
        # ═══════════════════════════════════════════════════════════════
        
        # Riesgo: Sin reviews
        if reviews_count == 0:
            risk_signals.append("Sin historial de reviews")
            risk_penalty += self.PENALTY_NO_REVIEWS
        
        # Riesgo: Rating muy bajo
        if rating > 0 and rating < 3.0:
            risk_signals.append(f"Rating bajo ({rating:.1f}⭐)")
            risk_penalty += self.PENALTY_LOW_RATING
        
        # Riesgo: Pocas reviews
        if 0 < reviews_count < self.REVIEWS_MINIMAL:
            risk_signals.append(f"Muy pocas reviews ({reviews_count})")
            risk_penalty += self.PENALTY_FEW_REVIEWS
        
        # Riesgo: Precios sospechosos (muy bajos vs mercado)
        if avg_price and market_avg_price and market_avg_price > 0:
            price_ratio = avg_price / market_avg_price
            if price_ratio < 0.3:  # 70% más barato que el mercado
                risk_signals.append(f"Precios anormalmente bajos ({price_ratio*100:.0f}% del mercado)")
                risk_penalty += self.PENALTY_SUSPRICIOUS_PRICE
        
        # Riesgo: Cuenta nueva
        if account_age_days and account_age_days < 30:
            risk_signals.append(f"Cuenta nueva ({account_age_days} días)")
            risk_penalty += self.PENALTY_NEW_ACCOUNT
        
        # ═══════════════════════════════════════════════════════════════
        # 3. CALCULAR SCORE FINAL
        # ═══════════════════════════════════════════════════════════════
        
        base_score = rating_score + reviews_score + activity_score
        total_score = max(0, min(100, base_score - risk_penalty))
        
        # ═══════════════════════════════════════════════════════════════
        # 4. CLASIFICAR
        # ═══════════════════════════════════════════════════════════════
        
        tier, emoji, recommendation = self._classify_score(
            total_score, risk_signals, reviews_count
        )
        
        logger.debug(
            f"Score calculado para {username}: {total_score}/100 ({tier.value}) | "
            f"Rating:{rating_score} Reviews:{reviews_score} Activity:{activity_score} "
            f"Penalty:{risk_penalty}"
        )
        
        return SellerScore(
            username=username,
            total_score=total_score,
            tier=tier,
            emoji=emoji,
            rating_score=rating_score,
            reviews_score=reviews_score,
            activity_score=activity_score,
            risk_penalty=risk_penalty,
            risk_signals=risk_signals,
            recommendation=recommendation
        )
    
    def _calculate_rating_score(self, rating: float) -> int:
        """
        Calcula score basado en rating (0-40 pts).
        5⭐ = 40pts, 4⭐ = 32pts, etc.
        """
        if rating <= 0:
            return 0
        normalized = min(5.0, max(0, rating))
        return int((normalized / 5.0) * self.WEIGHT_RATING)
    
    def _calculate_reviews_score(self, reviews_count: int) -> int:
        """
        Calcula score basado en número de reviews (0-30 pts).
        Más reviews = más confianza, con diminishing returns.
        """
        if reviews_count >= self.REVIEWS_EXCELLENT:
            return self.WEIGHT_REVIEWS
        elif reviews_count >= self.REVIEWS_GOOD:
            # Escala logarítmica entre 20-100 reviews
            ratio = (reviews_count - self.REVIEWS_GOOD) / (self.REVIEWS_EXCELLENT - self.REVIEWS_GOOD)
            return int(20 + (ratio * 10))
        elif reviews_count >= self.REVIEWS_MINIMAL:
            # Escala entre 5-20 reviews
            ratio = (reviews_count - self.REVIEWS_MINIMAL) / (self.REVIEWS_GOOD - self.REVIEWS_MINIMAL)
            return int(10 + (ratio * 10))
        elif reviews_count > 0:
            # 1-4 reviews = 5-9 pts
            return 5 + reviews_count
        else:
            return 0
    
    def _calculate_activity_score(self, items_count: int) -> int:
        """
        Calcula score basado en actividad/items (0-30 pts).
        """
        if items_count >= 50:
            return self.WEIGHT_ACTIVITY
        elif items_count >= 10:
            return int(15 + (items_count / 50) * 15)
        elif items_count > 0:
            return int((items_count / 10) * 15)
        else:
            return 0
    
    def _classify_score(
        self,
        total_score: int,
        risk_signals: List[str],
        reviews_count: int
    ) -> tuple:
        """
        Clasifica el score en tier y genera recomendación.
        """
        if total_score >= self.THRESHOLD_CONFIABLE and reviews_count >= self.REVIEWS_GOOD:
            tier = SellerTier.CONFIABLE
            emoji = "🟢"
            recommendation = "Vendedor confiable, puedes comprar"
        elif total_score >= self.THRESHOLD_NEUTRAL:
            tier = SellerTier.NEUTRAL
            emoji = "🟡"
            recommendation = "Revisa bien antes de comprar"
        else:
            tier = SellerTier.RIESGOSO
            emoji = "🔴"
            recommendation = "Alto riesgo, compra con precaución"
        
        return tier, emoji, recommendation
    
    def get_quick_summary(self, score: SellerScore) -> str:
        """Resumen ultra simple: emoji + score + 1 recomendación"""
        return f"{score.emoji} {score.total_score}/100 - {score.recommendation}"


# Instancia global del motor
try:
    scoring_engine = SellerScoringEngine()
except Exception as e:
    logger.error(f"Error inicializando SellerScoringEngine: {e}")
    scoring_engine = None
