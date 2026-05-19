from __future__ import annotations

from dataclasses import dataclass, field

from backend.engine.roles import Role, DEFAULT_SETUP


@dataclass
class GameConfig:
    """Configuration for a game / tournament."""
    setup: dict[Role, int] = field(default_factory=lambda: dict(DEFAULT_SETUP))
    num_games: int = 1
    log_dir: str = "logs"
    log_format: str = "json"  # json, rich
    seed: int | None = None
    agent_names: dict[str, str] = field(default_factory=dict)
