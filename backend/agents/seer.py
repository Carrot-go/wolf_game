from __future__ import annotations

import random
from typing import TYPE_CHECKING

from backend.agents.base import BaseAgent

if TYPE_CHECKING:
    from backend.engine.state import VisibleState


class SeerAgent(BaseAgent):
    """Rule-based seer: investigate suspicious players, report findings strategically."""

    def __init__(self, name: str = "", reveal_threshold: int = 1):
        super().__init__(name=name)
        self.reveal_threshold = reveal_threshold
        self._bad_found: list[str] = []

    async def act(self, visible: VisibleState) -> str | None:
        """Choose investigation target — prefer unchecked players."""
        unchecked = [
            pid for pid in visible.alive_players
            if pid != visible.player_id and pid not in visible.investigated
        ]
        if not unchecked:
            return None
        return random.choice(unchecked)

    async def think(self, visible: VisibleState, action_type: str) -> str:
        if action_type == "night_act":
            unchecked = [pid for pid in visible.alive_players if pid != visible.player_id and pid not in visible.investigated]
            return f"我今晚可以查验 {'、'.join(unchecked[:3])} 中的一人。优先查那些发言可疑的，或者等会看我能不能找到狼人。"
        if action_type == "speak":
            bad = [pid for pid, t in visible.investigated.items() if t == "werewolf"]
            if bad:
                return f"我已经查到了 {'、'.join(bad)} 是狼人！现在要决定是否跳身份报查验。如果跳，狼人今晚会来杀我。如果这轮不跳，可能错失放逐狼人的机会。"
            return f"目前还没有查到狼人，暂时藏一下身份比较安全。发言时表现得像个普通村民就好。"
        if action_type == "vote":
            bad = [pid for pid, t in visible.investigated.items() if t == "werewolf" and pid in visible.alive_players]
            if bad:
                return f"已验证 {bad[0]} 是狼人，当然要投他。希望其他好人能跟上。"
            return f"没有明确目标，先跟票试试。注意观察谁在带节奏。"
        return ""

    async def speak(self, visible: VisibleState) -> str:
        """Reveal findings strategically. Don't reveal too early."""
        # Track werewolves found
        self._bad_found = [
            pid for pid, team in visible.investigated.items()
            if team == "werewolf"
        ]

        if visible.round >= self.reveal_threshold and self._bad_found:
            wolf_list = "、".join(self._bad_found)
            return f"我是预言家，昨晚查验了 {wolf_list} 是狼人，请大家跟我投票。"
        elif visible.round >= self.reveal_threshold:
            good = [pid for pid, t in visible.investigated.items() if t == "villager"]
            if good:
                return f"我是预言家，查验了 {good[0]} 是好人。"
            return f"我是预言家，目前还没有查到狼人，希望大家谨慎投票。"

        return random.choice([
            f"我暂时没有什么特别的信息，听听大家的看法。",
            f"大家注意发言中的逻辑漏洞，狼人就在我们中间。",
        ])

    async def vote(self, visible: VisibleState) -> str | None:
        """Vote for known werewolves, otherwise follow suspicions."""
        if self._bad_found:
            alive_bad = [pid for pid in self._bad_found if pid in visible.alive_players]
            if alive_bad:
                return alive_bad[0]

        candidates = [pid for pid in visible.alive_players if pid != visible.player_id]
        if not candidates:
            return None
        return random.choice(candidates)
