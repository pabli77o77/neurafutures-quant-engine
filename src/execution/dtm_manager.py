import asyncio
from typing import Dict, Optional

class DTMManager:
    """
    Dynamic Trade Management (DTM) - Gestión dinámica de la vida del trade.
    
    Se encarga de ajustar niveles de SL/TP post-entrada basándose en la 
    volatilidad (ATR) y el progreso del PnL.
    """
    
    # Constantes de configuración (valores de ejemplo sanitizados)
    BREAKEVEN_TRIGGER = 1.5  # Activar cuando PnL > 1.5× riesgo inicial
    TRAILING_ACTIVATION = 2.0 # Activar trailing stop cuando PnL > 2.0× riesgo inicial
    ATR_SL_MULTIPLIER = 2.0   # Multiplicador ATR para el trailing stop
    
    def __init__(self, config: Optional[Dict] = None):
        self.config = config or {}
        self.tp_levels = self.config.get('tp_levels', [0.25, 0.50, 0.25]) # 3 niveles de TP

    async def process_position(self, position: Dict, current_price: float, atr: float, session_state) -> Dict:
        """
        Evalúa y aplica ajustes a una posición abierta.
        
        Args:
            position: Diccionario con datos de la posición (entry, sl, side, etc.)
            current_price: Precio actual del mercado (Mark Price)
            atr: Volatilidad actual (Average True Range)
            session_state: Estado global del bot
            
        Returns:
            Diccionario con las acciones tomadas (ajustes de SL/TP).
        """
        actions = {'sl_updated': False, 'tp_executed': False}
        
        entry_price = position['entry_price']
        side = position['side']
        initial_risk = abs(entry_price - position['initial_sl'])
        current_pnl_r = abs(current_price - entry_price) / initial_risk if initial_risk > 0 else 0
        
        # 1. Gestión de Breakeven
        if current_pnl_r >= self.BREAKEVEN_TRIGGER and position['sl'] != entry_price:
            position['sl'] = entry_price
            actions['sl_updated'] = True
            actions['reason'] = 'Breakeven activated'
            
        # 2. Trailing Stop Adaptativo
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
