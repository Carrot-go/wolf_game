from __future__ import annotations

from typing import TYPE_CHECKING

from backend.engine.roles import Role, Team
from backend.engine.state import GameEvent, GamePhase

if TYPE_CHECKING:
    from backend.engine.state import GameState
    from backend.agents.base import BaseAgent


class PhaseManager:
    """Drives game phase transitions. Each phase calls the relevant agents."""

    def __init__(self, state: GameState, agents: dict[str, BaseAgent]):
        self.state = state
        self.agents = agents

    async def run_round(self) -> list[GameEvent]:
        """Execute one full game round (night + day). Returns new events."""
        events: list[GameEvent] = []

        # Night phases
        events += await self._phase_guard()
        if await self._check_game_over():
            return events

        events += await self._phase_werewolf()
        if await self._check_game_over():
            return events

        events += await self._phase_witch()
        if await self._check_game_over():
            return events

        events += await self._phase_seer()

        # Resolve night
        events += self._resolve_night()

        if await self._check_game_over():
            return events

        # Day phases
        events += await self._phase_announce()
        if await self._check_game_over():
            return events

        events += await self._phase_speech()
        events += await self._phase_vote()
        events += self._resolve_vote()

        if await self._check_game_over():
            return events

        # Hunter's last shot
        events += self._resolve_hunter_shot()

        return events

    async def _check_game_over(self) -> bool:
        from backend.engine.rules import is_game_over
        return is_game_over(self.state)

    # ── Night sub-phases ──────────────────────────────────────────

    async def _phase_guard(self) -> list[GameEvent]:
        self.state.phase = GamePhase.NIGHT_GUARD
        guards = [a for a in self.state.alive_players() if a.role == Role.GUARD]
        if not guards:
            return []
        guard = guards[0]
        agent = self.agents[guard.player_id]
        visible = self.state.get_visible_state(guard.player_id)
        events: list[GameEvent] = []
        # Internal thought
        thought = await agent.think(visible, "night_act")
        if thought:
            tevt = GameEvent(event_type="internal_thought", actor_id=guard.player_id, role="guard", content=thought)
            self.state.emit(tevt)
            events.append(tevt)
        target = await agent.act(visible)
        self.state.night_guard_target = target
        self.state.guard_last_protected = target
        if target and target in self.state.players:
            self.state.players[target].protected = True
        event = GameEvent(
            event_type="night_action", actor_id=guard.player_id,
            role="guard", target_id=target, content="守卫守护了目标"
        )
        self.state.emit(event)
        events.append(event)
        return events

    async def _phase_werewolf(self) -> list[GameEvent]:
        self.state.phase = GamePhase.NIGHT_WEREWOLF
        wolves = [a for a in self.state.alive_players() if a.role == Role.WEREWOLF]
        if not wolves:
            return []

        events: list[GameEvent] = []
        # Werewolves vote on kill target (simple majority)
        votes: dict[str, int] = {}
        for wolf in wolves:
            agent = self.agents[wolf.player_id]
            visible = self.state.get_visible_state(wolf.player_id)
            thought = await agent.think(visible, "night_act")
            if thought:
                tevt = GameEvent(event_type="internal_thought", actor_id=wolf.player_id, role="werewolf", content=thought)
                self.state.emit(tevt)
                events.append(tevt)
            target = await agent.act(visible)
            if target:
                votes[target] = votes.get(target, 0) + 1

        # Pick the most-voted target
        target = None
        if votes:
            target = max(votes, key=lambda k: votes[k])
            self.state.night_kill_target = target

        for wolf in wolves:
            evt = GameEvent(
                event_type="night_action", actor_id=wolf.player_id,
                role="werewolf", target_id=target if votes else None,
                content=f"狼人选择击杀 {target}" if votes else "狼人未达成一致"
            )
            self.state.emit(evt)
            events.append(evt)
        return events

    async def _phase_witch(self) -> list[GameEvent]:
        self.state.phase = GamePhase.NIGHT_WITCH
        witches = [a for a in self.state.alive_players() if a.role == Role.WITCH]
        if not witches:
            return []
        witch = witches[0]
        agent = self.agents[witch.player_id]
        visible = self.state.get_visible_state(witch.player_id)
        events: list[GameEvent] = []
        thought = await agent.think(visible, "night_act")
        if thought:
            tevt = GameEvent(event_type="internal_thought", actor_id=witch.player_id, role="witch", content=thought)
            self.state.emit(tevt)
            events.append(tevt)
        action_type, target = await agent.act(visible)  # returns ("save"|"poison"|"pass", target|None)

        if action_type == "save" and self.state.witch_antidote:
            self.state.night_witch_save = True
            self.state.witch_antidote = False
            evt = GameEvent(
                event_type="night_action", actor_id=witch.player_id,
                role="witch", target_id=self.state.night_kill_target,
                content="女巫使用了解药"
            )
            self.state.emit(evt)
            events.append(evt)
        elif action_type == "poison" and self.state.witch_poison and target:
            self.state.night_witch_poison = target
            self.state.witch_poison = False
            evt = GameEvent(
                event_type="night_action", actor_id=witch.player_id,
                role="witch", target_id=target, content="女巫使用了毒药"
            )
            self.state.emit(evt)
            events.append(evt)
        else:
            evt = GameEvent(
                event_type="night_action", actor_id=witch.player_id,
                role="witch", target_id=None, content="女巫未使用药水"
            )
            self.state.emit(evt)
            events.append(evt)
        return events

    async def _phase_seer(self) -> list[GameEvent]:
        self.state.phase = GamePhase.NIGHT_SEER
        seers = [a for a in self.state.alive_players() if a.role == Role.SEER]
        if not seers:
            return []
        seer = seers[0]
        agent = self.agents[seer.player_id]
        visible = self.state.get_visible_state(seer.player_id)
        events: list[GameEvent] = []
        thought = await agent.think(visible, "night_act")
        if thought:
            tevt = GameEvent(event_type="internal_thought", actor_id=seer.player_id, role="seer", content=thought)
            self.state.emit(tevt)
            events.append(tevt)
        target = await agent.act(visible)
        if target and target in self.state.players:
            team = self.state.players[target].role.team.value
            self.state.night_seer_result = (target, team)
            self.state.seer_investigated[target] = team
            evt = GameEvent(
                event_type="night_action", actor_id=seer.player_id,
                role="seer", target_id=target,
                content=f"预言家查验了 {target}，结果是 {team}"
            )
            self.state.emit(evt)
            events.append(evt)
        return events

    # ── Night resolution ───────────────────────────────────────────

    def _resolve_night(self) -> list[GameEvent]:
        """Determine who dies from night actions."""
        events: list[GameEvent] = []
        deaths: list[str] = []

        kill = self.state.night_kill_target
        if kill:
            saved = self.state.night_witch_save
            guarded = (kill == self.state.night_guard_target)
            if saved or guarded:
                evt = GameEvent(
                    event_type="night_result", content=f"{kill} 从狼人刀口下被救活",
                    target_id=kill
                )
                events.append(evt)
            else:
                deaths.append(kill)

        poison = self.state.night_witch_poison
        if poison and poison not in deaths:
            deaths.append(poison)

        for pid in deaths:
            if pid in self.state.players:
                self.state.players[pid].alive = False
                self.state.deaths_this_round.append(pid)
                evt = GameEvent(
                    event_type="player_death", target_id=pid,
                    content=f"{pid} 在夜晚死亡",
                    extra={"role": self.state.players[pid].role.value}
                )
                self.state.emit(evt)
                events.append(evt)

        return events

    # ── Day phases ─────────────────────────────────────────────────

    async def _phase_announce(self) -> list[GameEvent]:
        self.state.phase = GamePhase.DAY_ANNOUNCE
        deaths = self.state.deaths_this_round
        if not deaths:
            evt = GameEvent(event_type="announcement", content="天亮了，昨晚是平安夜")
            self.state.emit(evt)
            return [evt]
        evt = GameEvent(
            event_type="announcement",
            content=f"天亮了，昨晚死亡: {', '.join(deaths)}"
        )
        self.state.emit(evt)
        return [evt]

    async def _phase_speech(self) -> list[GameEvent]:
        self.state.phase = GamePhase.DAY_SPEECH
        events: list[GameEvent] = []
        alive = self.state.alive_players()
        for player in alive:
            agent = self.agents[player.player_id]
            visible = self.state.get_visible_state(player.player_id)
            # Internal thought before speaking
            thought = await agent.think(visible, "speak")
            if thought:
                tevt = GameEvent(event_type="internal_thought", actor_id=player.player_id, role=player.role.value, content=thought)
                self.state.emit(tevt)
                events.append(tevt)
            speech = await agent.speak(visible)
            self.state.speeches.append({"player_id": player.player_id, "content": speech})
            evt = GameEvent(
                event_type="speech", actor_id=player.player_id,
                role=player.role.value, content=speech
            )
            self.state.emit(evt)
            events.append(evt)
        return events

    async def _phase_vote(self) -> list[GameEvent]:
        self.state.phase = GamePhase.DAY_VOTE
        events: list[GameEvent] = []
        alive = self.state.alive_players()
        for player in alive:
            agent = self.agents[player.player_id]
            visible = self.state.get_visible_state(player.player_id)
            # Internal thought before voting
            thought = await agent.think(visible, "vote")
            if thought:
                tevt = GameEvent(event_type="internal_thought", actor_id=player.player_id, role=player.role.value, content=thought)
                self.state.emit(tevt)
                events.append(tevt)
            target = await agent.vote(visible)
            self.state.votes[player.player_id] = target
            evt = GameEvent(
                event_type="vote", actor_id=player.player_id,
                role=player.role.value, target_id=target,
                content=f"{player.player_id} 投票给 {target or '弃权'}"
            )
            self.state.emit(evt)
            events.append(evt)
        return events

    def _resolve_vote(self) -> list[GameEvent]:
        self.state.phase = GamePhase.DAY_RESULT
        counts: dict[str, int] = {}
        for target in self.state.votes.values():
            if target:
                counts[target] = counts.get(target, 0) + 1

        events: list[GameEvent] = []
        if not counts:
            evt = GameEvent(event_type="elimination", content="无人被投票放逐")
            self.state.emit(evt)
            events.append(evt)
            return events

        max_votes = max(counts.values())
        top = [pid for pid, c in counts.items() if c == max_votes]
        eliminated = top[0]  # simpler: first in tie

        self.state.players[eliminated].alive = False
        self.state.deaths_this_round.append(eliminated)
        evt = GameEvent(
            event_type="elimination", target_id=eliminated,
            content=f"{eliminated} 被投票放逐，身份: {self.state.players[eliminated].role.display_name}",
            extra={"role": self.state.players[eliminated].role.value, "votes": counts}
        )
        self.state.emit(evt)
        events.append(evt)
        return events

    def _resolve_hunter_shot(self) -> list[GameEvent]:
        """Hunter's dying shot if they were eliminated today."""
        events: list[GameEvent] = []
        for pid in self.state.deaths_this_round:
            player = self.state.players.get(pid)
            if player and player.role == Role.HUNTER and player.poisoned is False:
                # Hunter was eliminated by vote
                pass  # Hunter shot handled in main loop via agent callback
        return events
