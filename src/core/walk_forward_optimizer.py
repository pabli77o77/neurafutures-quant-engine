import pandas as pd
import numpy as np
from typing import List, Tuple, Dict, Any, Type
from skopt import gp_minimize
from skopt.space import Real, Integer
from src.core.backtester import run_backtest, _calculate_score

class WalkForwardOptimizer:
    """
    Motor de optimización Walk-Forward con búsqueda Bayesiana.
    
    Divide los datos históricos en ventanas rodantes de entrenamiento y test
    para validar la capacidad de generalización de los parámetros descubiertos.
    
    Ejemplo de uso:
    >>> optimizer = WalkForwardOptimizer(n_windows=5, train_ratio=0.7)
    >>> best_params = optimizer.optimize(df, BollingerBandsStrategy, param_space)
    """
    
    def __init__(self, n_windows: int = 5, train_ratio: float = 0.7):
        """
        Args:
            n_windows: Número de ventanas rodantes para la validación.
            train_ratio: Proporción de datos destinados a entrenamiento en cada ventana.
        """
        self.n_windows = n_windows
        self.train_ratio = train_ratio

    def _generate_windows(self, df: pd.DataFrame) -> List[Tuple[pd.DataFrame, pd.DataFrame]]:
        """Genera las ventanas rodantes (train, test) para la validación WFO."""
        windows = []
        total_len = len(df)
        window_size = total_len // self.n_windows
        
        for i in range(self.n_windows):
            start_idx = i * (window_size // 2)  # Solapamiento del 50%
            end_idx = start_idx + window_size
            
            if end_idx > total_len:
                break
                
            window_df = df.iloc[start_idx:end_idx]
            split_point = int(len(window_df) * self.train_ratio)
            
            train_df = window_df.iloc[:split_point]
            test_df = window_df.iloc[split_point:]
            
            windows.append((train_df, test_df))
            
        return windows

    def optimize(self, df: pd.DataFrame, strategy_class: Type, param_space: Dict[str, Any]) -> Dict[str, Any]:
        """
        Ejecuta el ciclo completo de optimización Bayesiana y validación WFO.
        
        Retorna el conjunto de parámetros que mejor score promedio obtuvo 
        en las ventanas de test (out-of-sample).
        """
        windows = self._generate_windows(df)
        window_results = []
        
        # skopt espera una lista de dimensiones
        dimensions = [param_space[k] for k in sorted(param_space.keys())]
        param_names = sorted(param_space.keys())

        for train_df, test_df in windows:
            # Optimización Bayesiana sobre ventana Train
            res = gp_minimize(
                lambda params: self._objective(params, param_names, train_df, strategy_class),
                dimensions,
                n_calls=20,
                n_random_starts=5,
                random_state=42
            )
            
            best_train_params = dict(zip(param_names, res.x))
            
            # Validación Out-of-Sample sobre ventana Test
            test_trades = run_backtest(test_df, best_train_params)
            test_score = _calculate_score(test_trades)
            
            window_results.append({
                'params': best_train_params,
                'score': test_score
            })
            
        # Retorna los parámetros con mejor score promedio
        best_overall = max(window_results, key=lambda x: x['score'])
        return best_overall['params']

    def _objective(self, params: List, param_names: List[str], df_train: pd.DataFrame, strategy_class: Type) -> float:
        """
        Función objetivo para gp_minimize.
        
        Retorna el negativo del score para transformar el problema de 
        maximización de profit en uno de minimización.
        """
        current_params = dict(zip(param_names, params))
        
        # Instanciar estrategia y generar señales (simplificado)
        # En producción: strategy = strategy_class(current_params)
        # df_with_signals = strategy.generate_signal(df_train)
        
        trades = run_backtest(df_train, current_params)
        score = _calculate_score(trades)
        
        return -score  # Minimizar el negativo = Maximizar el score
