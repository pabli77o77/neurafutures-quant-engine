# NeuraFutures Quant Engine ⚡

**Portfolio Showcase Version** - Motor de Ejecución Algorítmica con Gestión de Riesgo Dinámica.

## 📋 Descripción General
NeuraFutures es un motor de trading cuantitativo de alto rendimiento diseñado para la ejecución asíncrona en mercados de futuros. A diferencia de los bots tradicionales, integra una capa de **Gestión de Riesgo Reactiva** que ajusta la exposición en tiempo real basándose en inteligencia fundamental externa.

## 🏗️ Arquitectura del Sistema

El motor opera bajo un ciclo de validación continua y ejecución no bloqueante:

```mermaid
graph LR
    A[External Intelligence<br/>Signal] -->|Async Listener| B(Risk Manager)
    B -->|Adjust Leverage| C{Execution Core}
    D[Strategy Logic] -->|Trade Idea| E[Monte Carlo Validator]
    E -->|Robustness Check| C
    C -->|Async Order| F[OKX Exchange API]
```

## 🚀 Key Engineering Highlights

Este proyecto exhibe competencias críticas en desarrollo de sistemas financieros:

*   **Asynchronous Event Loop**: Arquitectura construida enteramente sobre `asyncio` para minimizar la latencia de red y procesar múltiples sockets de WebSockets (Orderbook, Ticker, Account) concurrentemente sin bloqueos.
*   **Monte Carlo Simulation**: Módulo de validación estadística (`src/core/monte_carlo_validator.py`) que somete las estrategias a miles de permutaciones (shuffling/bootstrap) para estimar la **Probabilidad de Ruina** y el **VaR (Value at Risk)** antes de desplegar capital real.
*   **Adaptive Risk Management**: Implementación del patrón *Observer* en el cliente de inteligencia, permitiendo que el bot entre en "Safety Mode" automáticamente ante cisnes negros o sentimiento de mercado negativo.

## 🛡️ Privacy & IP Notice

> **Showcase Version**: This repository contains a sanitized version of the algorithmic execution engine.
>
> *   **Excluded**: Proprietary trading strategies, indicator combinations, and live execution logs.
> *   **Included**: Execution infrastructure, risk management modules, and validation tools.
> *   **Purpose**: To demonstrate proficiency in Python asynchronous programming and quantitative finance architecture.

## 🛠️ Tech Stack
*   **Core**: Python 3.10+, Asyncio
*   **Math/Stats**: NumPy, SciPy
*   **Exchange Integration**: OKX API (V5)
*   **Validation**: Monte Carlo Methods, Walk-Forward Analysis Framework
