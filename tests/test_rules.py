"""Tests for win condition checking and game rules."""

import pytest
from backend.engine.roles import Role, Team
from backend.engine.state import GameState
from backend.engine.rules import check_win, is_game_over


def make_state(roles: dict[str, Role], alive: set[str] | None = None) -> GameState:
    state = GameState(roles)
    if alive is not None:
        for pid in state.players:
            state.players[pid].alive = pid in alive
    return state


def test_villagers_win_when_no_werewolves():
    state = make_state({
        "P1": Role.VILLAGER, "P2": Role.SEER, "P3": Role.HUNTER,
    })
    assert check_win(state) == Team.VILLAGER


def test_werewolves_win_when_equal():
    state = make_state({
        "P1": Role.WEREWOLF, "P2": Role.WEREWOLF,
        "P3": Role.VILLAGER, "P4": Role.VILLAGER,
    })
    assert check_win(state) == Team.WEREWOLF


def test_werewolves_win_when_more():
    state = make_state({
        "P1": Role.WEREWOLF, "P2": Role.WEREWOLF, "P3": Role.WEREWOLF,
        "P4": Role.VILLAGER, "P5": Role.VILLAGER,
    })
    assert check_win(state) == Team.WEREWOLF


def test_game_continues():
    state = make_state({
        "P1": Role.WEREWOLF, "P2": Role.WEREWOLF,
        "P3": Role.VILLAGER, "P4": Role.VILLAGER, "P5": Role.SEER,
    })
    # 2 werewolves vs 3 villagers — should continue
    assert check_win(state) is None
    assert not is_game_over(state)


def test_game_over_detected():
    state = make_state({"P1": Role.WEREWOLF, "P2": Role.VILLAGER})
    assert is_game_over(state)
