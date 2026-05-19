from __future__ import annotations

import random
from typing import Callable

from backend.engine.roles import Role, Team, DEFAULT_SETUP
from backend.engine.state import GameState, GamePhase, GameEvent
from backend.engine.phases import PhaseManager
from backend.engine.rules import check_win
from backend.agents.base import BaseAgent
from backend.utils.logger import GameLogger

# Type for a factory that creates an agent given a player_id
AgentFactory = Callable[[str], BaseAgent]


class WerewolfGame:
    """Top-level game orchestrator.

    Usage:
        game = WerewolfGame(
            role_factories={Role.WEREWOLF: lambda pid: WerewolfAgent(), ...},
            setup=DEFAULT_SETUP,
        )
        result = await game.run()
    """

    def __init__(
        self,
        role_factories: dict[Role, AgentFactory],
        logger: GameLogger | None = None,
        setup: dict[Role, int] | None = None,
        on_event: Callable | None = None,  # async (event: GameEvent) -> None
    ):
        self.logger = logger or GameLogger()
        self.on_event = on_event
        self.setup = setup or DEFAULT_SETUP

        # 1. Assign roles to player IDs
        self.player_roles = self._assign_roles()

        # 2. Create agents based on assigned roles
        self.agents: dict[str, BaseAgent] = {}
        for pid, role in self.player_roles.items():
            factory = role_factories[role]
            agent = factory(pid)
            agent.on_game_start(pid, role)
            self.agents[pid] = agent

        self.state = GameState(self.player_roles)
        self.phase_manager = PhaseManager(self.state, self.agents)

    def _assign_roles(self) -> dict[str, Role]:
        """Shuffle roles across player slots."""
        role_pool: list[Role] = []
        for role, count in self.setup.items():
            role_pool.extend([role] * count)

        random.shuffle(role_pool)
        return {f"Player_{i+1}": role for i, role in enumerate(role_pool)}

    async def run(self) -> dict:
        """Run the game to completion. Returns the game result."""
        self.logger.game_start(self.state)
        if self.on_event:
            await self.on_event(GameEvent(
                event_type="game_start", phase="init", round=0,
                extra={"players": {pid: p.role.value for pid, p in self.state.players.items()}},
            ))

        while True:
            self.state.round += 1
            self.state.reset_round_state()
            self.logger.round_start(self.state)
            if self.on_event:
                await self.on_event(GameEvent(
                    event_type="round_start", phase="", round=self.state.round,
                ))

            events = await self.phase_manager.run_round()

            for evt in events:
                self.logger.log_event(evt)
                if self.on_event:
                    await self.on_event(evt)

            winner = check_win(self.state)
            if winner:
                self.state.phase = GamePhase.GAME_OVER
                result = self._build_result(winner)
                self.logger.game_end(result)
                if self.on_event:
                    await self.on_event(GameEvent(
                        event_type="game_end", phase="game_over", round=self.state.round,
                        extra={"winner": result["winner"], "rounds": result["rounds"], "players": result["players"]},
                    ))
                return result

    def _build_result(self, winner: Team) -> dict:
        return {
            "winner": winner.value,
            "rounds": self.state.round,
            "players": {
                pid: {
                    "role": p.role.value,
                    "alive": p.alive,
                }
                for pid, p in self.state.players.items()
            },
            "events": [
                {
                    "round": e.round,
                    "phase": e.phase,
                    "type": e.event_type,
                    "actor": e.actor_id,
                    "role": e.role,
                    "target": e.target_id,
                    "content": e.content,
                    "extra": e.extra,
                }
                for e in self.state.events
            ],
        }
