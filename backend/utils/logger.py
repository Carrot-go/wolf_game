from __future__ import annotations

import json
import os
from datetime import datetime
from typing import TYPE_CHECKING

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text

if TYPE_CHECKING:
    from backend.engine.state import GameState, GameEvent

ROLE_COLORS = {
    "werewolf": "red",
    "villager": "green",
    "seer": "cyan",
    "witch": "magenta",
    "hunter": "yellow",
    "guard": "blue",
}

ROLE_ICONS = {
    "werewolf": "[W]",
    "villager": "[V]",
    "seer": "[S]",
    "witch": "[Wt]",
    "hunter": "[H]",
    "guard": "[G]",
}


class GameLogger:
    """Structured JSON logger + rich console output."""

    def __init__(self, log_dir: str = "logs", to_console: bool = True):
        self.log_dir = log_dir
        self.to_console = to_console
        self.console = Console() if to_console else None
        os.makedirs(log_dir, exist_ok=True)

        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.game_id: str | None = None
        self._json_file: str | None = None
        self._json_entries: list[dict] = []

    def game_start(self, state: GameState) -> None:
        self.game_id = f"{self.session_id}_g{state.round}"
        self._json_file = os.path.join(self.log_dir, f"{self.game_id}.json")
        self._json_entries = []

        if self.console:
            self.console.rule("[bold yellow]狼人杀 - 游戏开始[/]")

        self._log_json({
            "type": "game_start",
            "players": {
                pid: {"role": p.role.value}
                for pid, p in state.players.items()
            },
        })

    def round_start(self, state: GameState) -> None:
        if self.console:
            self.console.rule(f"[bold]第 {state.round} 轮[/]")

    def log_event(self, event: GameEvent) -> None:
        entry = {
            "round": event.round,
            "phase": event.phase,
            "type": event.event_type,
            "actor": event.actor_id,
            "role": event.role,
            "target": event.target_id,
            "content": event.content,
            "extra": event.extra,
        }
        self._log_json(entry)
        self._log_console(event)

    def game_end(self, result: dict) -> None:
        self._log_json({
            "type": "game_end",
            "winner": result["winner"],
            "rounds": result["rounds"],
            "players": result["players"],
        })

        # Flush JSON
        if self._json_file:
            with open(self._json_file, "w", encoding="utf-8") as f:
                json.dump(self._json_entries, f, ensure_ascii=False, indent=2)

        if self.console:
            winner_text = "狼人" if result["winner"] == "werewolf" else "村民"
            self.console.rule(f"[bold green]游戏结束 — {winner_text} 获胜[/]")

            table = Table(title="最终身份")
            table.add_column("玩家", style="cyan")
            table.add_column("身份", style="yellow")
            table.add_column("存活", style="green")
            for pid, info in result["players"].items():
                icon = ROLE_ICONS.get(info["role"], "")
                table.add_row(pid, f"{icon} {info['role']}", "Y" if info["alive"] else "N")
            self.console.print(table)

    def _log_json(self, entry: dict) -> None:
        self._json_entries.append(entry)

    def _log_console(self, event: GameEvent) -> None:
        if not self.console:
            return

        match event.event_type:
            case "night_action":
                icon = ROLE_ICONS.get(event.role or "", "")
                color = ROLE_COLORS.get(event.role or "", "white")
                self.console.print(f"  [NIGHT] [{color}]{icon} {event.role}[/] {event.content}")

            case "announcement":
                self.console.print(f"\n[bold white]{event.content}[/]")

            case "speech":
                icon = ROLE_ICONS.get(event.role or "", "")
                color = ROLE_COLORS.get(event.role or "", "white")
                self.console.print(
                    Panel(
                        event.content,
                        title=f"[{color}]{icon} {event.actor_id}[/]",
                        border_style=color,
                    )
                )

            case "vote":
                color = ROLE_COLORS.get(event.role or "", "white")
                self.console.print(f"  [VOTE] [{color}]{event.actor_id}[/] -> {event.target_id or '弃权'}")

            case "elimination":
                self.console.print(f"\n[bold red]! {event.content}[/]")

            case "player_death":
                self.console.print(f"  [DEAD] {event.content}")

            case "night_result":
                self.console.print(f"  [INFO] {event.content}")
