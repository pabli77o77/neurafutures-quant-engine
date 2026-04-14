import pandas as pd
from typing import Dict, List, Optional
from src.strategies.base_strategy import BaseStrategy

class BollingerBandsStrategy(BaseStrategy):
    """
    Estrategia de Reversión a la Media basada en Bandas de Bollinger.
    
    Esta estrategia funciona de forma óptima en regímenes "Laterales",
    donde el precio tiende a oscilar entre las bandas extremas. Utiliza
    RSI para confirmar sobreventa/sobrecompra y ADX para asegurar que
    no estamos entrando en contra de una tendencia fuerte.
    """
    
    @property
    def required_params(self) -> List[str]:
        return ["sl_multiplier", "tp_multiplier", "rsi_oversold", "rsi_overbought"]

    def _validate_params(self) -> None:
        for param in self.required_params:
            if param not in self.params:
                raise ValueError(f"Falta parámetro requerido: {param}")

    def generate_signal(self, df: pd.DataFrame) -> Optional[Dict]:
        """
        Analiza el DataFrame y retorna señal si se cumplen las condiciones.
        """
        if len(df) < 2:
            return None
            
        last_row = df.iloc[-1]
        prev_row = df.iloc[-2]
        
        # Filtros de régimen (Solo operar en Lateral o Tendencia débil)
        if last_row['regime'] not in ["Lateral", "Indefinido"]:
            return None
            
        signal = None
        
        # Lógica para LONG: 
        # Precio toca banda inferior + RSI < oversold + Volumen alto
        if (last_row['close'] <= last_row['bb_lower'] and 
            last_row['rsi'] < self.params['rsi_oversold'] and
            last_row['volume_ratio'] > 1.2):
            
            signal = self._build_signal('LONG', last_row)
            
        # Lógica para SHORT: 
        # Precio toca banda superior + RSI > overbought + Volumen alto
        elif (last_row['close'] >= last_row['bb_upper'] and 
              last_row['rsi'] > self.params['rsi_overbought'] and
              last_row['volume_ratio'] > 1.2):
              
            signal = self._build_signal('SHORT', last_row)
            
        return signal

    def _build_signal(self, direction: str, row: pd.Series) -> Dict:
        """Calcula niveles de SL y TP basándose en el ancho de las bandas."""
        entry = row['close']
        bb_width = row['bb_upper'] - row['bb_lower']
        
        if direction == 'LONG':
            sl = entry - (bb_width * self.params['sl_multiplier'])
            tp = entry + (bb_width * self.params['tp_multiplier'])
        else:
            sl = entry + (bb_width * self.params['sl_multiplier'])
            tp = entry - (bb_width * self.params['tp_multiplier'])
            
        rrr = abs(tp - entry) / abs(entry - sl) if abs(entry - sl) > 0 else 0
        
        return {
            'direction': direction,
            'entry_price': entry,
            'sl': sl,
            'tp': tp,
            'rrr': rrr,
            'confidence': 0.85 if row['volume_ratio'] > 2.0 else 0.70
        }
