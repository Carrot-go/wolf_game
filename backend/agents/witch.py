from __future__ import annotations

import random
from typing import TYPE_CHECKING

from backend.agents.base import BaseAgent

if TYPE_CHECKING:
    from backend.engine.state import VisibleState


class WitchAgent(BaseAgent):
    """Rule-based witch: save early, poison when confident."""

    async def act(self, visible: VisibleState) -> tuple[str, str | None]:
        """Decide whether to use antidote or poison. Returns (action, target)."""
        # Antidote logic: save on first night or if target seems important
        if visible.antidote_available and visible.killed_target:
            if visible.round == 1:
                return ("save", None)
            # Save if killed target is not suspicious
            return ("save", None)

        # Poison logic: use if have a strong suspect
        if visible.poison_available and visible.round >= 2:
            suspects = self._find_suspects(visible)
            if suspects:
                return ("poison", random.choice(suspects))

        return ("pass", None)

    async def think(self, visible: VisibleState, action_type: str) -> str:
        if action_type == "night_act":
            parts = []
            if visible.antidote_available and visible.killed_target:
                parts.append(f"有人被杀了({visible.killed_target})，我在想要不要用解药。第{visible.round}轮了，解药要用在关键人物身上。")
            elif visible.antidote_available:
                parts.append("今晚没人被杀，解药还在。")
            if visible.poison_available:
                parts.append("毒药还在，如果有确定的目标可以考虑毒杀，但要谨慎。")
            return " ".join(parts) if parts else "今晚没什么需要做的。"
        if action_type == "speak":
            return f"我是女巫，{'解药和毒药都还在' if visible.antidote_available and visible.poison_available else '药水已部分使用'}。发言要谨慎，不能轻易暴露身份。同时观察谁在说谎。"
        if action_type == "vote":
            return f"投票时注意观察发言是否有矛盾。如果有明确的信息表明某人是狼人，就跟票；否则先保守投票。"
        return ""

    async def speak(self, visible: VisibleState) -> str:
        """Speak carefully — witch is a valuable role."""
        if visible.poison_available and visible.antidote_available:
            return f"我是普通村民，先听听大家的发言再做判断。"
        else:
            return f"我在认真听每个人的发言。有些人说话前后矛盾，值得怀疑。"

    async def vote(self, visible: VisibleState) -> str | None:
        """Vote for suspects."""
        suspects = self._find_suspects(visible)
        if suspects:
            return random.choice(suspects)
        candidates = [pid for pid in visible.alive_players if pid != visible.player_id]
        if not candidates:
            return None
        return random.choice(candidates)

    def _find_suspects(self, visible: VisibleState) -> list[str]:
        """Heuristic: find players who voted for dead villagers."""
        suspects = []
        for speech in visible.speeches:
            pid = speech.get("player_id", "")
            content = speech.get("content", "")
            if pid != visible.player_id and len(content) < 10:
                suspects.append(pid)
        return suspects
