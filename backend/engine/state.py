from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any

from backend.engine.roles import Role, Team


class GamePhase(Enum):
    INIT = auto()
    NIGHT_GUARD = auto()
    NIGHT_WEREWOLF = auto()
    NIGHT_WITCH = auto()
    NIGHT_SEER = auto()
    DAY_ANNOUNCE = auto()
    DAY_SPEECH = auto()
    DAY_VOTE = auto()
    DAY_RESULT = auto()
    GAME_OVER = auto()


@dataclass
class Player:
    player_id: str
    role: Role
    alive: bool = True
    protected: bool = False       # guarded this round
    poisoned: bool = False        # poisoned by witch
    votes_received: int = 0       # current round vote count


@dataclass
class GameEvent:
    """Structured event emitted by the game engine."""
    event_type: str  # night_action, death, speech, vote, elimination, game_end
    phase: str = ""
    round: int = 0
    actor_id: str | None = None
    role: str | None = None
    target_id: str | None = None
    content: str = ""
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass
class VisibleState:
    """
    The information visible to a specific agent.
    This is the ONLY view of the game that an agent receives — strict info isolation.
    """
    player_id: str
    my_role: Role
    my_team: Team
    round: int
    phase: str
    alive: bool

    # Public info
    alive_players: list[str]       # player_ids still alive
    dead_players: list[str]        # player_ids who died
    deaths_this_round: list[str]   # who died this round
    speeches: list[dict[str, str]] # {player_id, content} for this round

    vote_results: dict[str, int]   # {player_id: vote_count}

    # Role-specific private info
    werewolf_partners: list[str]   # known only to werewolves
    investigated: dict[str, str]   # {player_id: role} for seer
    antidote_available: bool       # witch
    poison_available: bool         # witch
    killed_target: str | None      # witch — who was killed tonight
    last_guarded: str | None       # guard's last protect target


class GameState:
    """Full game state — the source of truth. Agents never see this directly."""

    def __init__(self, player_roles: dict[str, Role]):
        self.players: dict[str, Player] = {
            pid: Player(player_id=pid, role=role)
            for pid, role in player_roles.items()
        }
        self.round: int = 0
        self.phase: GamePhase = GamePhase.INIT
        self.turn_order: list[str] = list(player_roles.keys())

        # Night action accumulators
        self.night_guard_target: str | None = None
        self.night_kill_target: str | None = None
        self.night_witch_save: bool = False
        self.night_witch_poison: str | None = None
        self.night_seer_result: tuple[str, str] | None = None

        # Witch inventory
        self.witch_antidote: bool = True
        self.witch_poison: bool = True

        # Guard memory
        self.guard_last_protected: str | None = None

        # Seer memory
        self.seer_investigated: dict[str, str] = {}  # {player_id: team}

        # Current round state
        self.speeches: list[dict[str, str]] = []
        self.votes: dict[str, str | None] = {}  # {voter_id: target_id}
        self.deaths_this_round: list[str] = []

        # History
        self.events: list[GameEvent] = []

    def emit(self, event: GameEvent) -> None:
        event.round = self.round
        event.phase = self.phase.name
        self.events.append(event)

    def get_visible_state(self, player_id: str) -> VisibleState:
        """Construct the restricted view of the game for a specific agent."""
        player = self.players[player_id]
        if not player.alive:
            return VisibleState(
                player_id=player_id,
                my_role=player.role,
                my_team=player.role.team,
                round=self.round,
                phase=self.phase.name,
                alive=False,
                alive_players=[p.player_id for p in self.players.values() if p.alive],
                dead_players=self._dead_ids(),
                deaths_this_round=list(self.deaths_this_round),
                speeches=list(self.speeches),
                vote_results=self._vote_counts(),
                werewolf_partners=[],
                investigated={},
                antidote_available=False,
                poison_available=False,
                killed_target=None,
                last_guarded=None,
            )

        visible = VisibleState(
            player_id=player_id,
            my_role=player.role,
            my_team=player.role.team,
            round=self.round,
            phase=self.phase.name,
            alive=True,
            alive_players=[p.player_id for p in self.players.values() if p.alive],
            dead_players=self._dead_ids(),
            deaths_this_round=list(self.deaths_this_round),
            speeches=list(self.speeches),
            vote_results=self._vote_counts(),
            werewolf_partners=[],
            investigated={},
            antidote_available=False,
            poison_available=False,
            killed_target=None,
            last_guarded=None,
        )

        # Role-specific private info
        match player.role:
            case Role.WEREWOLF:
                visible.werewolf_partners = [
                    p.player_id for p in self.players.values()
                    if p.role == Role.WEREWOLF and p.player_id != player_id
                ]
            case Role.SEER:
                visible.investigated = dict(self.seer_investigated)
            case Role.WITCH:
                visible.antidote_available = self.witch_antidote
                visible.poison_available = self.witch_poison
                visible.killed_target = self.night_kill_target
            case Role.GUARD:
                visible.last_guarded = self.guard_last_protected

        return visible

    def _dead_ids(self) -> list[str]:
        return [p.player_id for p in self.players.values() if not p.alive]

    def _vote_counts(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for target in self.votes.values():
            if target:
                counts[target] = counts.get(target, 0) + 1
        return counts

    def alive_players(self) -> list[Player]:
        return [p for p in self.players.values() if p.alive]

    def alive_werewolves(self) -> list[Player]:
        return [p for p in self.alive_players() if p.role.team == Team.WEREWOLF]

    def alive_villagers(self) -> list[Player]:
        return [p for p in self.alive_players() if p.role.team == Team.VILLAGER]

    def reset_round_state(self) -> None:
        """Reset per-round accumulators for the next round."""
        self.night_guard_target = None
        self.night_kill_target = None
        self.night_witch_save = False
        self.night_witch_poison = None
        self.night_seer_result = None
        self.speeches = []
        self.votes = {}
        self.deaths_this_round = []
        # Reset protection status
        for p in self.players.values():
            p.protected = False
            p.votes_received = 0
