from enum import Enum, auto
from dataclasses import dataclass, field
from typing import Callable, Any


class Team(Enum):
    WEREWOLF = "werewolf"
    VILLAGER = "villager"


class Role(Enum):
    WEREWOLF = "werewolf"
    VILLAGER = "villager"
    SEER = "seer"
    WITCH = "witch"
    HUNTER = "hunter"
    GUARD = "guard"

    @property
    def team(self) -> Team:
        return _ROLE_TEAM[self]

    @property
    def display_name(self) -> str:
        return _ROLE_DISPLAY[self]


_ROLE_TEAM = {
    Role.WEREWOLF: Team.WEREWOLF,
    Role.VILLAGER: Team.VILLAGER,
    Role.SEER: Team.VILLAGER,
    Role.WITCH: Team.VILLAGER,
    Role.HUNTER: Team.VILLAGER,
    Role.GUARD: Team.VILLAGER,
}

_ROLE_DISPLAY = {
    Role.WEREWOLF: "狼人",
    Role.VILLAGER: "村民",
    Role.SEER: "预言家",
    Role.WITCH: "女巫",
    Role.HUNTER: "猎人",
    Role.GUARD: "守卫",
}

# Default 9-player configuration
DEFAULT_SETUP: dict[Role, int] = {
    Role.WEREWOLF: 3,
    Role.VILLAGER: 2,
    Role.SEER: 1,
    Role.WITCH: 1,
    Role.HUNTER: 1,
    Role.GUARD: 1,
}


@dataclass
class NightAction:
    """Represents a night action taken by an agent."""
    actor_id: str
    role: Role
    action_type: str  # "kill", "investigate", "save", "poison", "guard", "shoot"
    target_id: str | None = None


@dataclass
class DayAction:
    """Represents a day action — speech or vote."""
    actor_id: str
    action_type: str  # "speech", "vote"
    target_id: str | None = None  # for vote
    content: str = ""  # speech content
