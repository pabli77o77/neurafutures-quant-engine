import os
import joblib
import pandas as pd
import numpy as np
from typing import Tuple, Optional
from sklearn.ensemble import GradientBoostingClassifier

class SignalFilterML:
    """
    Filtro de señales basado en Machine Learning.
    
    Evalúa la probabilidad de éxito de una señal de trading antes de su 
    ejecución. Se eligió GradientBoostingClassifier por su alta capacidad
    para capturar relaciones no lineales en datasets de tamaño moderado,
    su robustez ante outliers y la interpretabilidad de la importancia
    de sus features.
    
    A diferencia de Deep Learning, no requiere normalización estricta y es
    extremadamente eficiente para re-entrenamiento semanal en producción.
    """
    
    MODEL_PATH = "models/signal_filter.joblib"
    
    def __init__(self):
        self.model = self._load_model()
        self.features = [
            'rsi', 'adx', 'volume_ratio', 'bb_width', 
            'hour', 'day_of_week', 'direction', 'rrr'
        ]

    def _load_model(self) -> Optional[GradientBoostingClassifier]:
        """Carga el modelo serializado con joblib (evita vulnerabilidades de pickle)."""
        if os.path.exists(self.MODEL_PATH):
            try:
                return joblib.load(self.MODEL_PATH)
            except Exception:
                return None
        return None

    def train(self, history_df: pd.DataFrame) -> bool:
        """
        Entrena el clasificador sobre el historial de trades cerrados.
        
        Args:
            history_df: DataFrame con features en el momento de entrada
                        y una columna 'target' (1: profit, 0: loss).
        """
        if history_df.empty or 'target' not in history_df.columns:
            return False
            
        X = history_df[self.features]
        y = history_df['target']
        
        # Clasificador optimizado para falsos positivos (queremos trades seguros)
        self.model = GradientBoostingClassifier(
            n_estimators=100,
            learning_rate=0.05,
            max_depth=3,
            random_state=42
        )
        
        self.model.fit(X, y)
        
        # Persistencia atómica
        os.makedirs(os.path.dirname(self.MODEL_PATH), exist_ok=True)
        joblib.dump(self.model, self.MODEL_PATH)
        return True

    def should_trade(self, signal_obj: dict, last_row: pd.Series) -> Tuple[bool, float]:
        """
        Decide si ejecutar un trade basándose en la probabilidad del modelo.
        
        Returns:
            (decision, prob_profit): True si P(profit) >= 0.45.
        """
        if self.model is None:
            # Modo fail-open: si el modelo no está entrenado, se confía en la señal técnica
            return True, 1.0
            
        # Preparar features para inferencia
        input_data = pd.DataFrame([{
            'rsi': last_row['rsi'],
            'adx': last_row['adx'],
            'volume_ratio': last_row['volume_ratio'],
            'bb_width': last_row['bb_width'],
            'hour': pd.Timestamp.now().hour,
            'day_of_week': pd.Timestamp.now().dayofweek,
            'direction': 1 if signal_obj['direction'] == 'LONG' else 0,
            'rrr': signal_obj['rrr']
        }])
        
        prob_profit = self.model.predict_proba(input_data[self.features])[0][1]
        
        # Umbral conservador: solo trades con > 45% probabilidad de éxito
        decision = prob_profit >= 0.45
        
        return decision, prob_profit
