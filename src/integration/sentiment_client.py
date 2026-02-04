import asyncio
import logging
from typing import Dict, Any, Optional
from pydantic import BaseModel, ValidationError, Field

# Configuración de Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - [SentimentClient] - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Replicación local del contrato para independencia
class SentimentPayload(BaseModel):
    symbol: str
    sentiment_score: float
    confidence: float
    timestamp: Any

class SentimentDrivenRiskManager:
    """
    Cliente de Integración Asíncrono.
    Actúa como un 'Listener' que adapta los parámetros de riesgo del motor de trading
    en función de la inteligencia externa recibida.
    
    Patrón de Diseño: Observer / Reactive Risk Management
    """
    def __init__(self, base_leverage: int = 10, max_position_size: float = 1.0):
        self.base_leverage = base_leverage
        self.max_pos_size = max_position_size
        
        # Estado interno (State Management)
        self.current_leverage = base_leverage
        self.safety_mode_active = False
        self.last_update = None
        
        logger.info(f"Risk Manager inicializado. Apalancamiento Base: {base_leverage}x")

    async def process_signal(self, payload_data: Dict[str, Any]) -> float:
        """
        Procesa una señal de sentimiento entrante y retorna el nuevo factor de riesgo.
        """
        try:
            # Validación estricta de datos entrantes
            signal = SentimentPayload(**payload_data)
            
            logger.info(f"Procesando señal de inteligencia: {signal.symbol} | Score: {signal.sentiment_score}")
            
            # Lógica de Adaptación de Riesgo (Risk Adjustment Logic)
            risk_factor = await self._calculate_risk_adjustment(signal.sentiment_score, signal.confidence)
            
            return risk_factor

        except ValidationError as e:
            logger.error(f"Señal inválida rechazada: {e}")
            return 1.0 # Retorno seguro (sin cambios)
        except Exception as e:
            logger.error(f"Error crítico procesando señal: {e}")
            return 1.0

    async def _calculate_risk_adjustment(self, score: float, confidence: float) -> float:
        """
        Calcula el multiplicador de riesgo basado en umbrales.
        Lógica extraída del motor de producción NeuraFutures.
        """
        # Simulación de latencia de cómputo (Non-blocking)
        await asyncio.sleep(0.01)

        # Escenario 1: Pánico de Mercado (Sentiment < -0.6)
        if score < -0.6 and confidence > 0.7:
            return await self._activate_safety_mode()
        
        # Escenario 2: Euforia Confirmada (Sentiment > 0.7)
        elif score > 0.7 and confidence > 0.8:
            return await self._boost_aggression()
            
        # Escenario 3: Mercado Neutral / Ruido
        else:
            if self.safety_mode_active:
                return await self._deactivate_safety_mode()
            return 1.0

    async def _activate_safety_mode(self) -> float:
        if not self.safety_mode_active:
            self.safety_mode_active = True
            logger.warning(">>> SAFETY MODE ACTIVADO: Reduciendo exposición al 50%.")
            self.current_leverage = self.base_leverage / 2
        return 0.5

    async def _deactivate_safety_mode(self) -> float:
        self.safety_mode_active = False
        logger.info(">>> Condición normalizada. Restaurando parámetros de riesgo estándar.")
        self.current_leverage = self.base_leverage
        return 1.0

    async def _boost_aggression(self) -> float:
        # Solo aumentamos si no estamos en modo seguridad
        if not self.safety_mode_active:
            logger.info(">>> OPORTUNIDAD DE ALTA CONVICCIÓN: Aumentando tamaño de posición (1.2x).")
            return 1.2
        return 1.0

# --- MOCK EJECUCIÓN ASÍNCRONA (Para demostración) ---
async def main_demo():
    client = SentimentDrivenRiskManager(base_leverage=20)
    
    # Simular flujo de señales
    signals = [
        {"symbol": "BTC", "sentiment_score": 0.2, "confidence": 0.5, "timestamp": "now"}, # Neutral
        {"symbol": "BTC", "sentiment_score": -0.8, "confidence": 0.9, "timestamp": "now"}, # Crash!
        {"symbol": "BTC", "sentiment_score": -0.5, "confidence": 0.4, "timestamp": "now"}, # Recuperación incierta
        {"symbol": "BTC", "sentiment_score": 0.1, "confidence": 0.6, "timestamp": "now"}, # Normalización
    ]
    
    for sig in signals:
        risk_mult = await client.process_signal(sig)
        print(f"   -> Multiplicador de Riesgo Aplicado: {risk_mult}x\n")
        await asyncio.sleep(0.5)

if __name__ == "__main__":
    asyncio.run(main_demo())