from __future__ import annotations

import random
from typing import TYPE_CHECKING

from backend.agents.base import BaseAgent

if TYPE_CHECKING:
    from backend.engine.state import VisibleState


class VillagerAgent(BaseAgent):
    """Rule-based villager: no special powers, analyze speeches and vote."""

    async def act(self, visible: VisibleState) -> None:
        """No night action for villagers."""
        return None

    async def think(self, visible: VisibleState, action_type: str) -> str:
        if action_type == "speak":
            return f"我是普通村民，没有任何特殊能力。只能通过仔细听每个人的发言来找出矛盾点。发言逻辑有漏洞的人很可能是狼人。"
        if action_type == "vote":
            return f"投票时要结合之前的发言。如果有人发言前后矛盾，或者故意带节奏，就很可疑。如果预言家已经跳了身份，就跟着预言家投。"
        return ""

    async def speak(self, visible: VisibleState) -> str:
        """Share observations from available public info."""
        if visible.deaths_this_round:
            deaths = "、".join(visible.deaths_this_round)
            return f"昨晚 {deaths} 死了。我觉得我们需要更仔细地分析每个人的发言。"

        if visible.round == 1:
            return f"第一轮信息比较少，建议大家先发言，我听听大家的看法。"

        # Analyze previous round's votes
        if visible.vote_results:
            top = max(visible.vote_results, key=lambda k: visible.vote_results[k])
            return f"上轮投票中 {top} 得到了最多的票，这很值得关注。"

        return random.choice([
            f"我觉得真正的狼人一定会尝试带节奏，大家要注意。",
            f"希望大家理性投票，不要被人利用。",
            f"作为村民，我觉得我们应该团结起来找出狼人。",
        ])

    async def vote(self, visible: VisibleState) -> str | None:
        """Vote for the player with shortest/least substantive speeches (heuristic)."""
        candidates = [pid for pid in visible.alive_players if pid != visible.player_id]
        if not candidates:
            return None

        # Heuristic: players with very short speeches may be wolves hiding
        for speech in visible.speeches:
            pid = speech.get("player_id", "")
            content = speech.get("content", "")
            if pid in candidates and len(content) < 15:
                return pid

        return random.choice(candidates)
