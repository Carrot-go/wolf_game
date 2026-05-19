"""Tests for role definitions and team assignments."""

from backend.engine.roles import Role, Team, DEFAULT_SETUP


def test_team_assignments():
    assert Role.WEREWOLF.team == Team.WEREWOLF
    assert Role.VILLAGER.team == Team.VILLAGER
    assert Role.SEER.team == Team.VILLAGER
    assert Role.WITCH.team == Team.VILLAGER
    assert Role.HUNTER.team == Team.VILLAGER
    assert Role.GUARD.team == Team.VILLAGER


def test_default_setup_total():
    assert sum(DEFAULT_SETUP.values()) == 9


def test_default_setup_has_all_roles():
    assert Role.WEREWOLF in DEFAULT_SETUP
    assert Role.VILLAGER in DEFAULT_SETUP
    assert Role.SEER in DEFAULT_SETUP
    assert Role.WITCH in DEFAULT_SETUP
    assert Role.HUNTER in DEFAULT_SETUP
    assert Role.GUARD in DEFAULT_SETUP


def test_display_names():
    assert Role.WEREWOLF.display_name == "狼人"
    assert Role.VILLAGER.display_name == "村民"
    assert Role.SEER.display_name == "预言家"
    assert Role.WITCH.display_name == "女巫"
    assert Role.HUNTER.display_name == "猎人"
    assert Role.GUARD.display_name == "守卫"
