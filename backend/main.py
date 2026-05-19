"""狼人杀 — 多智能体博弈系统 入口

Usage:
    python -m backend.main                  # Rule-based agents, 1 game
    python -m backend.main --llm            # LLM-powered agents, 1 game
    python -m backend.main --games 5 --llm  # LLM tournament of 5 games
"""

from __future__ import annotations

import asyncio
import argparse
import random

from backend.utils.encoding import configure_utf8_stdio
from backend.engine.game import WerewolfGame
from backend.engine.roles import Role, DEFAULT_SETUP
from backend.agents.werewolf import WerewolfAgent
from backend.agents.seer import SeerAgent
from backend.agents.witch import WitchAgent
from backend.agents.hunter import HunterAgent
from backend.agents.guard import GuardAgent
from backend.agents.villager import VillagerAgent
from backend.agents.llm_agents import (
    LLMWerewolfAgent,
    LLMSeerAgent,
    LLMWitchAgent,
    LLMHunterAgent,
    LLMGuardAgent,
    LLMVillagerAgent,
)
from backend.agents.llm import check_llm_ready
from backend.utils.logger import GameLogger


RULE_FACTORIES: dict[Role, callable] = {
    Role.WEREWOLF: lambda pid: WerewolfAgent(),
    Role.SEER: lambda pid: SeerAgent(),
    Role.WITCH: lambda pid: WitchAgent(),
    Role.HUNTER: lambda pid: HunterAgent(),
    Role.GUARD: lambda pid: GuardAgent(),
    Role.VILLAGER: lambda pid: VillagerAgent(),
}

LLM_FACTORIES: dict[Role, callable] = {
    Role.WEREWOLF: lambda pid: LLMWerewolfAgent(),
    Role.SEER: lambda pid: LLMSeerAgent(),
    Role.WITCH: lambda pid: LLMWitchAgent(),
    Role.HUNTER: lambda pid: LLMHunterAgent(),
    Role.GUARD: lambda pid: LLMGuardAgent(),
    Role.VILLAGER: lambda pid: LLMVillagerAgent(),
}


async def main() -> None:
    configure_utf8_stdio()

    parser = argparse.ArgumentParser(description="狼人杀 — 多智能体博弈系统")
    parser.add_argument("--games", type=int, default=1, help="对局数量")
    parser.add_argument("--seed", type=int, default=None, help="随机种子")
    parser.add_argument("--llm", action="store_true", help="使用 LLM 驱动发言和投票")
    args = parser.parse_args()

    if args.seed is not None:
        random.seed(args.seed)

    factories = LLM_FACTORIES if args.llm else RULE_FACTORIES
    mode = "LLM" if args.llm else "规则"

    if args.llm:
        error = check_llm_ready()
        if error:
            print(f"\n[错误] {error}\n")
            return

    if args.games == 1:
        logger = GameLogger(log_dir="logs", to_console=True)
        game = WerewolfGame(factories, logger=logger)
        result = await game.run()
        winner_cn = "狼人" if result["winner"] == "werewolf" else "村民"
        print(f"\n[{mode}] 结果: {winner_cn}获胜，共 {result['rounds']} 轮")
    else:
        print(f"[{mode}模式] 运行 {args.games} 局比赛...\n")
        results = []
        for g in range(args.games):
            game = WerewolfGame(
                factories,
                logger=GameLogger(log_dir="logs", to_console=False),
            )
            result = await game.run()
            results.append(result)
            winner_cn = "狼人" if result["winner"] == "werewolf" else "村民"
            print(f"  第 {g+1} 局: {winner_cn} 胜 ({result['rounds']} 轮)")

        werewolf_wins = sum(1 for r in results if r["winner"] == "werewolf")
        villager_wins = sum(1 for r in results if r["winner"] == "villager")
        print(f"\n总计: 狼人 {werewolf_wins} 胜, 村民 {villager_wins} 胜")
        if len(results) > 0:
            print(f"胜率: 狼人 {werewolf_wins/len(results):.1%}, 村民 {villager_wins/len(results):.1%}")


if __name__ == "__main__":
    asyncio.run(main())
