import pandas as pd
import numpy as np
from typing import List, Dict, Optional

# --- Constantes de Configuración ---
MIN_TRADES_FOR_SCORE = 5        # Mínimo de operaciones para que el score sea estadísticamente válido
PROFIT_FACTOR_SCALE = 10.0      # Escala para normalizar el Profit Factor en el score compuesto
NEGATIVE_SHARPE_DAMPEN = 0.1    # Amortiguación para Sharpe ratios negativos
ROBUSTNESS_PENALTY = 0.5        # Penalización por falta de consistencia entre ventanas
OKX_FUNDING_PERIOD_HOURS = 8    # Frecuencia de pagos de Funding Rate en OKX
INITIAL_BALANCE = 10_000.0      # Capital inicial por defecto para simulaciones
TAKER_FEE = 0.0005              # Comisión de ejecución (0.05%)

def run_backtest(df: pd.DataFrame, params: Dict, taker_fee: float = TAKER_FEE) -> List[Dict]:
    """
    Simula la ejecución de una estrategia sobre datos históricos OHLCV.
    
    Aplica lógica de comisiones y funding rates para replicar las condiciones
    reales de los futuros perpetuos de OKX.
    
    Args:
        df: DataFrame con datos históricos e indicadores.
        params: Diccionario de parámetros de la estrategia.
        taker_fee: Comisión por operación.
        
    Returns:
        Lista de diccionarios con el detalle de cada trade cerrado.
    """
    closed_trades = []
    current_position = None
    
    # Simulación vectorizada simplificada para showcase
    # En un entorno real, esto iteraría sobre eventos o usaría lógica vectorizada compleja
    for i in range(len(df)):
        row = df.iloc[i]
        
        # Lógica de Funding Rate (cada 8 horas)
        if i % OKX_FUNDING_PERIOD_HOURS == 0 and current_position:
            funding_rate = row.get('funding_rate', 0.0001)  # Default si no existe
            funding_payment = current_position['size'] * funding_rate
            current_position['pnl_amount'] -= funding_payment

        # Aquí vendría la lógica de entrada/salida disparada por la estrategia
        # Para el showcase, asumimos que la estrategia ya inyectó señales en el DF
        if row.get('signal') == 'LONG' and not current_position:
            current_position = {
                'entry_price': row['close'],
                'size': INITIAL_BALANCE / row['close'],
                'direction': 'LONG',
                'pnl_amount': 0.0
            }
        elif row.get('signal') == 'EXIT' and current_position:
            exit_price = row['close']
            pnl_pct = (exit_price / current_position['entry_price'] - 1)
            pnl_amount = (current_position['size'] * exit_price * pnl_pct) - (current_position['size'] * exit_price * taker_fee)
            
            closed_trades.append({
                'pnl_percentage': pnl_pct,
                'pnl_amount': pnl_amount,
                'direction': current_position['direction']
            })
            current_position = None
            
    return closed_trades

def _calculate_score(closed_trades: List[Dict]) -> float:
    """
    Calcula el score de robustez compuesto (0.0 a 1.0).
    
    Utiliza una ponderación multivariable para evitar el overfitting y premiar
    estrategias que mantienen métricas saludables en todas sus dimensiones.
    """
    if len(closed_trades) < MIN_TRADES_FOR_SCORE:
        return 0.0
        
    pnls = [t['pnl_percentage'] for t in closed_trades]
    metrics = _calculate_core_metrics(pnls)
    
    sharpe_ratio = metrics['sharpe_ratio']
    profit_factor = metrics['profit_factor']
    win_rate = len([p for p in pnls if p > 0]) / len(pnls)
    robustness = 1.0  # Simplificado: en producción mide varianza entre sub-ventanas
    
    # Safety net: PF <= 1.05 → score 0
    if profit_factor <= 1.05:
        return 0.0
        
    sharpe_component = sharpe_ratio if sharpe_ratio > 0 else sharpe_ratio * NEGATIVE_SHARPE_DAMPEN
    
    # Fórmula de Score Compuesto
    score = (0.35 * sharpe_component / 3.0 +
             0.30 * min(profit_factor / PROFIT_FACTOR_SCALE, 1.0) +
             0.15 * win_rate +
             0.20 * robustness)
             
    return max(0.0, min(score, 1.0))

def _calculate_core_metrics(pnl_percentages: List[float]) -> Dict[str, float]:
    """Calcula Sharpe Ratio y Profit Factor."""
    if not pnl_percentages:
        return {'sharpe_ratio': 0.0, 'profit_factor': 0.0}
        
    wins = [p for p in pnl_percentages if p > 0]
    losses = [abs(p) for p in pnl_percentages if p <= 0]
    
    profit_factor = sum(wins) / sum(losses) if sum(losses) > 0 else 10.0
    
    avg_return = np.mean(pnl_percentages)
    std_return = np.std(pnl_percentages)
    
    sharpe_ratio = (avg_return / std_return * np.sqrt(252)) if std_return > 0 else 0.0
    
    return {
        'sharpe_ratio': sharpe_ratio,
        'profit_factor': profit_factor
    }
