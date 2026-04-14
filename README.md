# NeuraFutures Quant Engine ⚡

**Portfolio Showcase Version** — Sistema de Trading Algorítmico Autónomo para Futuros Perpetuos.

> *"Evolucionar, no predecir."* — El sistema no intenta adivinar el mercado: descubre, valida estadísticamente y despliega estrategias con ventaja demostrable.

## Descripción General

NeuraFutures es un motor de trading cuantitativo de alta complejidad diseñado para operar **futuros perpetuos (SWAP)** en OKX de forma 100% autónoma. Su núcleo no es la ejecución de órdenes — es el **ciclo científico de validación de estrategias**: ninguna estrategia opera con capital real sin haber superado Walk-Forward Optimization, Bayesian parameter search y validación Monte Carlo.

El sistema integra además una capa de **inteligencia fundamental externa** (señales del `fundamental-intelligence-hub`) para ajustar la exposición en tiempo real según el sesgo macro del mercado.

## Arquitectura del Sistema

```mermaid
graph TD
    subgraph Discovery["🔬 Strategy Discovery Pipeline"]
        D1[Bayesian Optimizer<br/>scikit-optimize] -->|Candidate params| D2[Walk-Forward Validator<br/>WFO + K-Fold]
        D2 -->|Sharpe / PF / Win Rate| D3{Score ≥ threshold?}
        D3 -->|✅ Deploy| D4[(Active Strategies JSON)]
        D3 -->|❌ Reject| D1
    end

    subgraph Runtime["⚡ Runtime Execution Loop"]
        R1[OKX WebSocket<br/>Orderbook · Ticker] -->|Market data| R2[Signal Detector<br/>BB · EMA · MACD · Divergence]
        R2 -->|Raw signal| R3[ML Filter<br/>GradientBoosting]
        R3 -->|P·profit ≥ 0.45| R4[Risk Manager<br/>ATR-based SL/TP]
        R4 -->|Order| R5[OKX REST API V5]
        R5 -->|Fill confirmed| R6[DTM Manager<br/>Dynamic Trade Mgmt]
        R6 -->|Trailing SL · TP parciales| R5
    end

    subgraph State["🔒 State Management"]
        S1[StateManager<br/>asyncio.Lock] <-->|Thread-safe| R2
        S1 <-->|pending_opens set| R4
        S1 -->|Atomic writes| S2[(open_positions.json)]
    end

    D4 -->|Strategy configs| R2
    ExtSignal[🧠 Fundamental Intelligence<br/>Signal Feed] -->|Bias: alcista/bajista| R4
```

## Key Engineering Highlights

### Walk-Forward Optimization + Bayesian Search

El diferenciador central del sistema. En lugar de optimizar sobre todos los datos históricos (overfitting), el WFO divide los datos en ventanas rodantes de entrenamiento/test. Los parámetros se descubren vía **optimización Bayesiana** (`scikit-optimize`) sobre la ventana de entrenamiento y se validan out-of-sample en la ventana de test — rechazando automáticamente estrategias que no generalizan.

```
[──────── Train ────────][── Test ──]
         [──────── Train ────────][── Test ──]
                  [──────── Train ────────][── Test ──]
                            ↓
              Score = 0.35·Sharpe + 0.30·PF + 0.15·WinRate + 0.20·Robustness
```

### ML Signal Filter

Clasificador `GradientBoostingClassifier` entrenado sobre el historial de trades cerrados. Evalúa `P(profit)` para cada señal antes de ejecutar — señales con probabilidad < 0.45 son descartadas sin llegar al order manager. Se re-entrena semanalmente junto con el ciclo WFO.

**Features:** `RSI, ADX, Volume Ratio, Market Regime, Hour, Day of Week, Direction, RRR`

### Dynamic Trade Management (DTM)

Sistema de gestión post-entrada:
- **Trailing Stop** adaptativo basado en ATR
- **Take Profit parciales** en niveles configurables (25% / 50% / 25%)
- **Modo defensivo** automático al alcanzar breakeven
- **Circuit Breaker** por drawdown diario máximo

### Async Architecture & Race Condition Prevention

- Event loop único con `asyncio.gather` para N tareas concurrentes
- `StateManager(dict)` con propiedades tipadas encapsula el estado compartido
- `pending_opens: set` + doble-check bajo `asyncio.Lock` previene apertura doble del mismo símbolo entre timeframes concurrentes
- I/O a disco vía `asyncio.to_thread()` — nunca bloquea el event loop

### Atomic State Persistence

Las posiciones abiertas se persisten con el patrón `write-to-temp → os.replace()` (atómico en POSIX), garantizando que un crash nunca deja archivos corruptos.

## Stack Técnico

| Capa | Tecnología |
|------|-----------|
| Runtime | Python 3.10+, asyncio |
| Exchange | OKX API V5 (WebSocket + REST) |
| Optimización | scikit-optimize (Bayesian), NumPy, SciPy |
| ML | scikit-learn (GradientBoosting), joblib |
| Data | pandas |
| Notificaciones | python-telegram-bot |
| Validación | Walk-Forward, K-Fold, Monte Carlo |

## Métricas del Codebase

| Métrica | Valor |
|---------|-------|
| Módulos Python | 76 |
| Líneas de código | ~12,200 |
| Estrategias implementadas | 4 (BollingerBands, EMAPullback, MACDCrossover, Divergence) |
| Timeframes soportados | 15m, 1h, 4h (configurables) |

## Privacy & IP Notice

> Este repositorio es una versión de showcase del sistema de producción.
>
> - **Excluido:** Configuraciones de estrategias validadas, parámetros optimizados, historial de trades y logs operacionales.
> - **Incluido:** Infraestructura de ejecución, pipeline de validación, gestión de estado y arquitectura completa.
