from abc import ABC, abstractmethod
import pandas as pd

class BaseStrategy(ABC):
    """
    Contrato base para todas las estrategias de trading.
    
    Cada estrategia implementa generate_signal() con lógica vectorizada sobre
    el DataFrame de indicadores. El sistema de validación WFO llama a este método
    para backtesting y el motor de análisis lo llama en runtime.
    """
    
    def __init__(self, params: dict):
        self.params = params
        self._validate_params()
    
    @abstractmethod
    def generate_signal(self, df: pd.DataFrame) -> dict | None:
        """
        Analiza el DataFrame y retorna una señal de trading o None.
        
        Args:
            df: DataFrame con indicadores calculados por SignalDetector.
                Columnas requeridas: close, rsi, adx, ema_fast, ema_slow,
                bb_upper, bb_lower, macd, macd_signal, regime, volume_ratio.
        
        Returns:
            dict con keys: direction, entry_price, sl, tp, rrr, confidence.
            None si no hay señal válida.
        """
        pass
    
    @abstractmethod
    def _validate_params(self) -> None:
        """Valida que los parámetros requeridos estén presentes y en rango válido."""
        pass
    
    @property
    @abstractmethod
    def required_params(self) -> list[str]:
        """Lista de parámetros requeridos para esta estrategia."""
        pass
