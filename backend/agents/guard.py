from __future__ import annotations

import random
from typing import TYPE_CHECKING

from backend.agents.base import BaseAgent

if TYPE_CHECKING:
    from backend.engine.state import VisibleState


class GuardAgent(BaseAgent):
    """Rule-based guard: protect likely targets, don't reveal self."""

    async def act(self, visible: VisibleState) -> str | None:
        """Choose who to protect. Can't protect same player two nights in a row."""
        candidates = [
            pid for pid in visible.alive_players
            if pid != visible.last_guarded
        ]
        if not candidates:
            return None

        # Prefer protecting self early, then rotate
        if visible.round <= 2:
            return visible.player_id

        # Protect players who seem important (long speeches = engaged)
        long_speakers = []
        for speech in visible.speeches:
            if len(speech.get("content", "")) > 20:
                long_speakers.append(speech["player_id"])

        for pid in long_speakers:
            if pid in candidates:
                return pid

        return random.choice(candidates)

    async def think(self, visible: VisibleState, action_type: str) -> str:
        if action_type == "night_act":
            last = f"上一轮守的{visible.last_guarded}" if visible.last_guarded else "首轮"
            return f"我需要守护一个玩家。{last}，这次不能守同一个人。优先考虑可能被狼人盯上的目标，或者自守保命。"
        if action_type == "speak":
            return f"我是守卫，身份很重要但不能暴露。发言时表现得像个普通村民，同时观察谁最可疑——那些发言逻辑有漏洞的可能是狼人。"
        if action_type == "vote":
            return f"投票时按村民逻辑来分析。如果已经有人带队，可以跟票；如果没有明确目标，先投发言最反常的那个。"
        return ""

    async def speak(self, visible: VisibleState) -> str:
        """Hide guard identity."""
        return random.choice([
            f"我是村民，正在认真观察每个人的发言。",
            f"信息确实不多，但投票能看出一个人的立场。",
            f"希望大家都能坦诚地说出自己的判断。",
        ])

    async def vote(self, visible: VisibleState) -> str | None:
        """Vote based on speech analysis."""
        candidates = [pid for pid in visible.alive_players if pid != visible.player_id]
        if not candidates:
            return None
        return random.choice(candidates)
