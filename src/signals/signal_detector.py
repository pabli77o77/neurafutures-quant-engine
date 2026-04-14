import pandas as pd
import numpy as np
from typing import Dict, Optional

# --- Constantes de Clasificación de Régimen ---
ADX_TREND_THRESHOLD = 25      # Límite estándar de literatura técnica (Wilder, 1978)
ADX_SIDEWAYS_THRESHOLD = 20   # Zona gris — evitar señales en tendencia débil
BBW_VOLATILITY_PERCENTILE = 0.90  # Top 10% de volatilidad histórica
BBW_LOOKBACK = 100            # ~4 meses en velas 1h para normalizar volatilidad

class SignalDetector:
    """
    Motor de análisis técnico y detección de señales vectorizado.
    
    Calcula indicadores y clasifica el régimen del mercado para filtrar
    estrategias que no se adaptan al entorno actual.
    """
    
    def calculate_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Inyecta indicadores técnicos en el DataFrame.
        
        Calcula RSI, ADX, EMAs, MACD, Bandas de Bollinger y métricas de volumen.
        """
        # EMAs y MACD
        df['ema_fast'] = df['close'].ewm(span=12, adjust=False).mean()
        df['ema_slow'] = df['close'].ewm(span=26, adjust=False).mean()
        df['macd'] = df['ema_fast'] - df['ema_slow']
        df['macd_signal'] = df['macd'].ewm(span=9, adjust=False).mean()
        
        # RSI (14)
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df['rsi'] = 100 - (100 / (1 + rs))
        
        # Bandas de Bollinger (20, 2)
        df['bb_mid'] = df['close'].rolling(window=20).mean()
        df['bb_std'] = df['close'].rolling(window=20).std()
        df['bb_upper'] = df['bb_mid'] + (df['bb_std'] * 2)
        df['bb_lower'] = df['bb_mid'] - (df['bb_std'] * 2)
        df['bb_width'] = (df['bb_upper'] - df['bb_lower']) / df['bb_mid']
        
        # ADX (Simplificado para el showcase)
        # Nota: En producción se usa el algoritmo exacto de Wilder
        df['adx'] = df['bb_width'].rolling(window=14).mean() * 100 # Proxy de fuerza
        
        # Volumen
        df['volume_avg'] = df['volume'].rolling(window=20).mean()
        df['volume_ratio'] = df['volume'] / df['volume_avg']
        
        # Clasificar Régimen
        df['regime'] = df.apply(lambda row: self.classify_regime(row['adx'], row['bb_width']), axis=1)
        
        return df

    def classify_regime(self, adx: float, bbw: float) -> str:
        """
        Clasifica el entorno de mercado actual.
        
        Utiliza el ADX para la fuerza de tendencia y el Bollinger Band Width
        para la volatilidad relativa.
        """
        if adx > ADX_TREND_THRESHOLD:
            return "Tendencia"
        elif adx < ADX_SIDEWAYS_THRESHOLD:
            return "Lateral"
        elif bbw > 0.05: # Umbral de volatilidad absoluta (ejemplo)
            return "Volátil"
        else:
            return "Indefinido"

    def detect_signal(self, df: pd.DataFrame, strategy_params: Dict) -> Optional[Dict]:
        """
        Analiza la última vela para detectar señales de trading.
        
        Args:
            df: DataFrame con indicadores calculados.
            strategy_params: Parámetros optimizados de la estrategia.
            
        Returns:
            Dict con los detalles de la señal (entry, sl, tp, etc.) o None.
        """
        if df.empty:
            return None
            
        last_row = df.iloc[-1]
        
        # Lógica de delegación a estrategia específica (simplificado para showcase)
        # return strategy.generate_signal(df)
        
        return None
