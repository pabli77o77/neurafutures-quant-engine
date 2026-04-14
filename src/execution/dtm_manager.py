import asyncio
import logging
from typing import Dict, Optional

logger = logging.getLogger(__name__)

class DTMManager:
    """
    Dynamic Trade Management (DTM) - Gestión dinámica de la vida del trade.
    
    Se encarga de ajustar niveles de SL/TP post-entrada basándose en la 
    volatilidad (ATR) y el progreso del PnL.
    """
    
    # Constantes de configuración (valores de ejemplo sanitizados)
    BREAKEVEN_TRIGGER = 1.5   # Activar cuando PnL > 1.5× riesgo inicial
    TRAILING_ACTIVATION = 2.0  # Activar trailing stop cuando PnL > 2.0× riesgo inicial
    ATR_SL_MULTIPLIER = 2.0    # Multiplicador ATR para el trailing stop
    
    # Named constants para niveles de TP (PROMPT FIX)
    TP_LEVEL_1_RISK_RATIO = 1.0   # Cierra 25% de la posición
    TP_LEVEL_2_RISK_RATIO = 2.0   # Cierra 50% de la posición
    TP_LEVEL_3_RISK_RATIO = 3.5   # Cierra 25% restante
    
    def __init__(self, config: Optional[Dict] = None):
        self.config = config or {}
        # Ratios de cierre para cada nivel
        self.tp_ratios = [0.25, 0.50, 0.25]
        self.tp_risk_ratios = [
            self.TP_LEVEL_1_RISK_RATIO, 
            self.TP_LEVEL_2_RISK_RATIO, 
            self.TP_LEVEL_3_RISK_RATIO
        ]

    async def process_position(self, position: Dict, current_price: float, atr: float, session_state) -> Dict:
        """
        Evalúa y aplica ajustes a una posición abierta.
        
        Args:
            position: Diccionario con datos de la posición (entry, sl, side, etc.)
            current_price: Precio actual del mercado (Mark Price)
            atr: Volatilidad actual (Average True Range)
            session_state: Estado global del bot
            
        Returns:
            Diccionario con las acciones tomadas (ajustes de SL/TP, cierres parciales).
        """
        actions = {'sl_updated': False, 'tp_executed': False, 'action': None}
        
        entry_price = position['entry_price']
        side = position['side']
        initial_sl = position.get('initial_sl', position['sl'])
        initial_risk = abs(entry_price - initial_sl)
        
        if initial_risk <= 0:
            return actions

        # Calcular progreso de PnL en múltiplos de Riesgo (R)
        current_pnl_r = abs(current_price - entry_price) / initial_risk
        
        # Tracking de niveles alcanzados (tp_levels_hit)
        if 'tp_levels_hit' not in position:
            position['tp_levels_hit'] = [False, False, False]

        # 1. Lógica de Ejecución de Partial TPs (FIX REQUERIDO)
        for i, target_r in enumerate(self.tp_risk_ratios):
            if not position['tp_levels_hit'][i] and current_pnl_r >= target_r:
                # Nivel de TP alcanzado
                position['tp_levels_hit'][i] = True
                actions['tp_executed'] = True
                actions['action'] = 'partial_close'
                actions['size_ratio'] = self.tp_ratios[i]
                actions['tp_level'] = i + 1
                
                logger.info(
                    f"✅ [DTM] Partial TP {i+1} alcanzado ({target_r}R) para "
                    f"{position['symbol']} — cerrando {self.tp_ratios[i]*100:.0f}% de la posición"
                )
                
                # Una vez ejecutado un TP parcial, retornamos para que el executor procese
                return actions

        # 2. Gestión de Breakeven
        if current_pnl_r >= self.BREAKEVEN_TRIGGER and position['sl'] != entry_price:
            position['sl'] = entry_price
            actions['sl_updated'] = True
            actions['reason'] = 'Breakeven activated'
            logger.info(f"🛡️ [DTM] Stop Loss movido a Breakeven para {position['symbol']}")
            
        # 3. Trailing Stop Adaptativo (Intacto)
        if self._should_activate_trailing(position, current_pnl_r):
            new_sl = self._calculate_trailing_stop(position, current_price, atr)
            
            # Solo actualizar si el nuevo SL es más favorable
            if side == 'LONG' and new_sl > position['sl']:
                position['sl'] = new_sl
                actions['sl_updated'] = True
            elif side == 'SHORT' and new_sl < position['sl']:
                position['sl'] = new_sl
                actions['sl_updated'] = True
                
        return actions

    def _should_activate_trailing(self, position: Dict, current_pnl_r: float) -> bool:
        """Determina si se cumplen las condiciones para iniciar el trailing."""
        return current_pnl_r >= self.TRAILING_ACTIVATION

    def _calculate_trailing_stop(self, position: Dict, current_price: float, atr: float) -> float:
        """Calcula el nivel de stop dinámico basado en ATR."""
        if position['side'] == 'LONG':
            return current_price - (atr * self.ATR_SL_MULTIPLIER)
        else:
            return current_price + (atr * self.ATR_SL_MULTIPLIER)
