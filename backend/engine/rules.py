from __future__ import annotations

from typing import TYPE_CHECKING

from backend.engine.roles import Team

if TYPE_CHECKING:
    from backend.engine.state import GameState


def check_win(state: GameState) -> Team | None:
    """Return the winning team, or None if game continues."""
    werewolf_count = len(state.alive_werewolves())
    villager_count = len(state.alive_villagers())

    if werewolf_count == 0:
        return Team.VILLAGER
    if werewolf_count >= villager_count:
        return Team.WEREWOLF
    return None


def is_game_over(state: GameState) -> bool:
    return check_win(state) is not None
