"""Tests for game state and information isolation."""

import pytest
from backend.engine.roles import Role
from backend.engine.state import GameState


@pytest.fixture
def state():
    return GameState({
        "P1": Role.WEREWOLF,
        "P2": Role.WEREWOLF,
        "P3": Role.SEER,
        "P4": Role.WITCH,
        "P5": Role.VILLAGER,
        "P6": Role.VILLAGER,
    })


def test_werewolf_sees_partners(state):
    visible = state.get_visible_state("P1")
    assert "P2" in visible.werewolf_partners
    assert "P1" not in visible.werewolf_partners
    assert len(visible.werewolf_partners) == 1


def test_villager_sees_no_partners(state):
    visible = state.get_visible_state("P5")
    assert visible.werewolf_partners == []
    assert visible.investigated == {}


def test_seer_sees_investigations(state):
    state.seer_investigated["P1"] = "werewolf"
    state.seer_investigated["P5"] = "villager"
    visible = state.get_visible_state("P3")
    assert visible.investigated == {"P1": "werewolf", "P5": "villager"}


def test_witch_sees_potion_status(state):
    visible = state.get_visible_state("P4")
    assert visible.antidote_available is True
    assert visible.poison_available is True

    state.witch_antidote = False
    visible2 = state.get_visible_state("P4")
    assert visible2.antidote_available is False


def test_dead_player_gets_restricted_view(state):
    state.players["P1"].alive = False
    visible = state.get_visible_state("P1")
    assert visible.alive is False
    assert visible.werewolf_partners == []
    assert visible.investigated == {}


def test_info_isolation_between_roles(state):
    """A villager should not see seer's investigations or wolf partners."""
    state.seer_investigated["P1"] = "werewolf"
    visible = state.get_visible_state("P5")  # villager
    assert visible.investigated == {}
    assert visible.werewolf_partners == []
    assert not visible.antidote_available


def test_alive_dead_lists(state):
    state.players["P2"].alive = False
    state.players["P5"].alive = False
    visible = state.get_visible_state("P1")
    assert "P2" in visible.dead_players
    assert "P5" in visible.dead_players
    assert "P1" in visible.alive_players
    assert "P2" not in visible.alive_players
