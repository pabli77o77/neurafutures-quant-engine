# -*- coding: utf-8 -*-
"""
Módulo de Validación Estadística Avanzada (Monte Carlo)

Extracción del Core Logic de NeuraFutures para análisis de robustez.
Realiza pruebas de permutación sobre curvas de equidad para estimar riesgos de cola.
"""

import logging
import random
import numpy as np
from typing import List, Dict, Optional

# Configuración de Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - [MonteCarlo] - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class MonteCarloSimulator:
    """
    Motor de validación estocástica.
    Toma una serie histórica de trades y genera N futuros alternativos mediante
    Barajado (Shuffling) y Remuestreo con Reemplazo (Resampling).
    """
    def __init__(self, trades_pnl: List[float], initial_capital: float = 10000.0):
        """
        Args:
            trades_pnl: Lista de retornos (PnL) de cada operación individual.
            initial_capital: Capital inicial de la cuenta.
        """
        if not trades_pnl:
            raise ValueError("La lista de trades no puede estar vacía.")
            
        self.trades = np.array(trades_pnl)
        self.initial_capital = initial_capital
        self.results_matrix = None # Almacenará las curvas de equidad simuladas

    def run_simulation(self, iterations: int = 1000, method: str = 'shuffle') -> None:
        """
        Ejecuta la simulación masiva.
        
        Args:
            iterations: Número de 'universos paralelos' a simular.
            method: 'shuffle' (reordenar sin repetición) o 'bootstrap' (con reemplazo).
        """
        logger.info(f"Iniciando {iterations} iteraciones de Monte Carlo (Método: {method})...")
        
        final_equities = []
        
        # Pre-asignación de matriz para performance (NumPy Optimization)
        # Filas: Simulaciones, Columnas: Trades
        n_trades = len(self.trades)
        
        for _ in range(iterations):
            if method == 'shuffle':
                # Copia y barajado in-place para eficiencia de memoria
                sim_trades = np.copy(self.trades)
                np.random.shuffle(sim_trades)
            else:
                # Bootstrap con reemplazo
                sim_trades = np.random.choice(self.trades, size=n_trades, replace=True)
            
            # Cálculo vectorizado de la curva de equidad
            # cumsum() es mucho más rápido que iterar en Python puro
            equity_curve = self.initial_capital + np.cumsum(sim_trades)
            final_equities.append(equity_curve[-1])
        
        self.results_matrix = np.array(final_equities)
        logger.info("Simulación completada. Métricas listas para extracción.")

    def get_risk_metrics(self) -> Dict[str, str]:
        """
        Calcula métricas críticas de riesgo (VaR, Probabilidad de Ruina).
        """
        if self.results_matrix is None:
            raise RuntimeError("Debes ejecutar run_simulation() primero.")

        # 1. Probabilidad de Ruina (Drawdown > Capital Inicial)
        # Nota: En este modelo simple, ruina es terminar por debajo del inicio, 
        # en modelos complejos sería tocar 0 en cualquier punto de la curva.
        ruin_events = np.sum(self.results_matrix < self.initial_capital)
        prob_ruin = (ruin_events / len(self.results_matrix)) * 100

        # 2. Value at Risk (VaR) al 95% (Percentil 5)
        var_95 = np.percentile(self.results_matrix, 5)

        # 3. Esperanza Matemática (Media)
        expected_equity = np.mean(self.results_matrix)

        metrics = {
            "probability_of_loss": f"{prob_ruin:.2f}%",
            "var_95_equity": f"${var_95:.2f}",
            "expected_final_equity": f"${expected_equity:.2f}",
            "volatility_coefficient": f"{np.std(self.results_matrix):.2f}"
        }
        
        logger.info(f"Reporte de Riesgo Generado: Ruina={metrics['probability_of_loss']}, VaR95={metrics['var_95_equity']}")
        return metrics

# --- USAGE EXAMPLE (Para testeo directo) ---
if __name__ == '__main__':
    # Simulación de una estrategia ganadora pero volátil
    np.random.seed(42)
    # Generar 100 trades: media $50, desviación $200
    mock_trades = np.random.normal(loc=50, scale=200, size=100).tolist()
    
    mc = MonteCarloSimulator(trades_pnl=mock_trades, initial_capital=5000)
    mc.run_simulation(iterations=5000, method='shuffle')
    print(mc.get_risk_metrics())
