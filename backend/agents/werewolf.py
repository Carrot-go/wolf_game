from __future__ import annotations

import random
from typing import TYPE_CHECKING

from backend.agents.base import BaseAgent
from backend.engine.roles import Role

if TYPE_CHECKING:
    from backend.engine.state import VisibleState


class WerewolfAgent(BaseAgent):
    """Rule-based werewolf: coordinate kills, pretend to be villager during day."""

    async def act(self, visible: VisibleState) -> str | None:
        """Choose kill target: prefer players who speak more (likely power roles)."""
        candidates = [
            pid for pid in visible.alive_players
            if pid not in (visible.werewolf_partners + [visible.player_id])
        ]
        if not candidates:
            return None

        # Target players who made substantive speeches (likely power roles)
        long_speakers = []
        for speech in visible.speeches:
            pid = speech.get("player_id", "")
            content = speech.get("content", "")
            if pid in candidates and len(content) > 20:
                long_speakers.append(pid)
        if long_speakers:
            return random.choice(long_speakers)
        return random.choice(candidates)

    async def think(self, visible: VisibleState, action_type: str) -> str:
        if action_type == "night_act":
            partners = "、".join(visible.werewolf_partners)
            return f"我和狼队友 {partners} 需要在夜里击杀一个目标。优先找那些发言多、分析强的人，可能是预言家或女巫等神职。"
        if action_type == "speak":
            return f"我是狼人，白天必须伪装成村民。不能表现得太激进，也不能太沉默。如果发现有人在怀疑我的狼队友，我可以尝试转移焦点。"
        if action_type == "vote":
            return f"投票时要避开狼队友，同时看看其他狼队友投了谁，尽量跟票。如果村民之间互相怀疑，可以顺势而为。"
        return ""

    async def speak(self, visible: VisibleState) -> str:
        """Pretend to be a villager analyzing the situation."""
        templates = [
            f"我是普通村民，昨晚没听到什么动静。",
            f"我觉得我们需要更多信息，建议大家冷静分析。",
            f"我怀疑那些发言激进的人可能有问题。谨慎一点总没错。",
            f"现在信息太少，我暂时不站队，再听听看。",
        ]
        return random.choice(templates)

    async def vote(self, visible: VisibleState) -> str | None:
        """Vote with wolf pack, or target a non-wolf."""
        candidates = [
            pid for pid in visible.alive_players
            if pid != visible.player_id and pid not in visible.werewolf_partners
        ]
        if not candidates:
            return None
        # Follow votes if any partner already voted
        for target, count in visible.vote_results.items():
            if count >= 1 and target in candidates:
                return target
        return random.choice(candidates)
