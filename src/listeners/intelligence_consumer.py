from pydantic import BaseModel, Field, ValidationError
from typing import List, Optional
import json
import asyncio

# --- REPLICACIÓN DEL CONTRATO PARA INDEPENDENCIA (O compartido vía package) ---
class FundamentalIntelligenceData(BaseModel):
    overall_sentiment: float
    confidence_score: float
    top_impact_news: List[str]

# --- LÓGICA DE CONSUMO Y ADAPTACIÓN ---

class IntelligenceListener:
    """
    Consume datos del Hub Fundamental y ajusta la exposición al riesgo.
    """
    def __init__(self):
        self.risk_multiplier: float = 1.0
        self.base_risk_per_trade: float = 0.02 # 2% inicial

    async def consume_signal(self, json_payload: str):
        """
        Recibe, valida y procesa la señal de inteligencia.
        """
        try:
            # Validación estricta con Pydantic del JSON entrante
            data = FundamentalIntelligenceData.model_validate_json(json_payload)
            print(f"[Listener] Señal recibida. Sentimiento: {data.overall_sentiment} (Confianza: {data.confidence_score})")
            
            # Lógica de ajuste de riesgo:
            # Si el sentimiento es muy fuerte (> 0.7) y la confianza es alta (> 0.8), aumentamos riesgo.
            # Si el sentimiento es negativo (< -0.5), reducimos riesgo drásticamente.
            
            if data.overall_sentiment > 0.7 and data.confidence_score > 0.8:
                self.risk_multiplier = 1.5
                print(">>> MODO AGRESIVO: Multiplicador de riesgo ajustado a 1.5x")
            elif data.overall_sentiment < -0.5:
                self.risk_multiplier = 0.5
                print(">>> MODO DEFENSIVO: Multiplicador de riesgo reducido a 0.5x")
            else:
                self.risk_multiplier = 1.0
                print(">>> MODO NEUTRAL: Riesgo estándar")

            return self.risk_multiplier

        except ValidationError as e:
            print(f"[CRITICAL] Error de validación en la señal recibida: {e}")
            return 1.0 # Riesgo por defecto en caso de error

if __name__ == "__main__":
    # Simulación de recepción de señal
    async def test_consumer():
        listener = IntelligenceListener()
        mock_json = '{"overall_sentiment": 0.85, "confidence_score": 0.9, "top_impact_news": ["Bullish signal"]}'
        await listener.consume_signal(mock_json)

    # asyncio.run(test_consumer())
