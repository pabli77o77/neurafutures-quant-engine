import asyncio
from collections import defaultdict
from typing import Any

class StateManager(dict):
    """
    Encapsula el estado compartido del bot entre todas las tareas asíncronas.
    
    Hereda de dict para mantener compatibilidad con código existente que accede
    al estado via session_state["key"], mientras expone propiedades tipadas para
    uso idiomático y prevención de typos en claves críticas.
    """
    
    @property
    def open_trades(self) -> defaultdict:
        return self["open_trades"]
    
    @property
    def state_lock(self) -> asyncio.Lock:
        return self["state_lock"]
    
    @property
    def pending_opens(self) -> set:
        """
        Símbolos con apertura en curso. Previene race conditions donde dos
        timeframes del mismo símbolo detectan señal simultáneamente y abren
        posición doble antes de que la primera quede registrada en open_trades.
        """
        return self["pending_opens"]
    
    @property
    def new_trade_queue(self) -> asyncio.Queue:
        return self["new_trade_queue"]
    
    @property
    def notified_signals(self) -> dict:
        return self["notified_signals"]


def create_session_state() -> StateManager:
    """Inicializa el estado compartido con todos los campos requeridos."""
    return StateManager({
        "open_trades": defaultdict(list),
        "notified_signals": {},
        "pending_opens": set(),
        "new_trade_queue": asyncio.Queue(),
        "state_lock": asyncio.Lock(),
    })


session_state = create_session_state()
