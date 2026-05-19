from __future__ import annotations

import random
from typing import TYPE_CHECKING

from backend.agents.base import BaseAgent

if TYPE_CHECKING:
    from backend.engine.state import VisibleState


class HunterAgent(BaseAgent):
    """Rule-based hunter: hide identity, take someone down when eliminated."""

    async def act(self, visible: VisibleState) -> None:
        """No night action."""
        return None

    async def think(self, visible: VisibleState, action_type: str) -> str:
        if action_type == "speak":
            return f"我是猎人，死的时候可以开枪带人。现在要隐藏身份，发言像普通村民一样，以免被狼人优先刀掉或被投票放逐。"
        if action_type == "vote":
            return f"投票时注意观察。如果我被投出，可以开枪复仇，但最好不要走到那一步。先按村民的逻辑投票。"
        return ""

    async def speak(self, visible: VisibleState) -> str:
        """Act like a villager to avoid being targeted."""
        return random.choice([
            f"我是普通村民，没有什么特殊能力，希望大家坦诚交流。",
            f"我觉得投票要慎重，不要被带节奏。",
            f"每个人都要对自己的投票负责。",
        ])

    async def vote(self, visible: VisibleState) -> str | None:
        """Vote for the most suspicious player."""
        candidates = [pid for pid in visible.alive_players if pid != visible.player_id]
        if not candidates:
            return None
        # Vote for player who speaks the least (heuristic for wolf)
        speech_counts: dict[str, int] = {}
        for s in visible.speeches:
            pid = s.get("player_id", "")
            if pid:
                speech_counts[pid] = speech_counts.get(pid, 0) + 1
        suspicious = [p for p in candidates if p not in speech_counts]
        if suspicious:
            return random.choice(suspicious)
        return random.choice(candidates)
