from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from backend.engine.state import VisibleState


class BaseAgent(ABC):
    """Abstract base for all werewolf agents.

    Each agent receives only `VisibleState` — the restricted view of the game
    that their role permits. They must never access the full GameState.
    """

    def __init__(self, name: str = ""):
        self.name = name
        self.player_id: str = ""
        self.role: Any = None  # set by on_game_start

    def on_game_start(self, player_id: str, role: Any) -> None:
        self.player_id = player_id
        self.role = role

    @abstractmethod
    async def act(self, visible: VisibleState) -> Any:
        """Night action. Return type depends on role:
        - Werewolf: target_id (str)
        - Seer: target_id (str)
        - Witch: (action_type, target_id | None)
        - Guard: target_id (str)
        - Villager/Hunter: None
        """
        ...

    @abstractmethod
    async def speak(self, visible: VisibleState) -> str:
        """Daytime speech. Return what this agent says."""
        ...

    @abstractmethod
    async def vote(self, visible: VisibleState) -> str | None:
        """Daytime vote. Return target player_id or None to abstain."""
        ...

    async def think(self, visible: VisibleState, action_type: str) -> str:
        """Internal monologue before an action. Override for meaningful thoughts.
        action_type: 'night_act', 'speak', 'vote'
        """
        return ""
