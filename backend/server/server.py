"""FastAPI + WebSocket server for real-time game spectating.

Usage:
    python -m backend.server.server
    Then open http://localhost:8000 in a browser.
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from backend.utils.encoding import configure_utf8_stdio
from backend.engine.game import WerewolfGame
from backend.engine.roles import Role
from backend.engine.state import GameEvent
from backend.agents.werewolf import WerewolfAgent
from backend.agents.seer import SeerAgent
from backend.agents.witch import WitchAgent
from backend.agents.hunter import HunterAgent
from backend.agents.guard import GuardAgent
from backend.agents.villager import VillagerAgent
from backend.agents.llm_agents import (
    LLMWerewolfAgent, LLMSeerAgent, LLMWitchAgent,
    LLMHunterAgent, LLMGuardAgent, LLMVillagerAgent,
)
from backend.utils.logger import GameLogger

app = FastAPI(title="狼人杀 — 观战服务器")
configure_utf8_stdio()

RULE_FACTORIES: dict[Role, callable] = {
    Role.WEREWOLF: lambda pid: WerewolfAgent(),
    Role.SEER: lambda pid: SeerAgent(),
    Role.WITCH: lambda pid: WitchAgent(),
    Role.HUNTER: lambda pid: HunterAgent(),
    Role.GUARD: lambda pid: GuardAgent(),
    Role.VILLAGER: lambda pid: VillagerAgent(),
}

LLM_FACTORIES: dict[Role, callable] = {
    Role.WEREWOLF: lambda pid: LLMWerewolfAgent(),
    Role.SEER: lambda pid: LLMSeerAgent(),
    Role.WITCH: lambda pid: LLMWitchAgent(),
    Role.HUNTER: lambda pid: LLMHunterAgent(),
    Role.GUARD: lambda pid: LLMGuardAgent(),
    Role.VILLAGER: lambda pid: LLMVillagerAgent(),
}


class ConnectionManager:
    def __init__(self):
        self._connections: list[WebSocket] = []
        self._step_event = asyncio.Event()
        self._step_event.set()  # initially open (fast mode)
        self._delay: float = 0.0  # seconds between events, 0 = no delay

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self._connections.append(ws)

    def disconnect(self, ws: WebSocket):
        self._connections.remove(ws)

    def set_speed(self, speed: str):
        """Configure event pacing. 'fast' (0), 'normal' (1.5s), 'slow' (3s), 'step' (manual)."""
        if speed == "fast":
            self._delay = 0.0
            self._step_event.set()  # don't block
        elif speed == "normal":
            self._delay = 1.5
            self._step_event.set()
        elif speed == "slow":
            self._delay = 3.0
            self._step_event.set()
        elif speed == "step":
            self._delay = 0.0
            self._step_event.clear()  # block until 'next' is sent

    def next_step(self):
        """Advance one step in manual mode."""
        self._step_event.set()

    async def broadcast(self, data: dict):
        text = json.dumps(data, ensure_ascii=False)
        dead: list[WebSocket] = []
        for ws in self._connections:
            try:
                await ws.send_text(text)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self._connections.remove(ws)

    async def _wait_step(self, event: GameEvent):
        """Wait for step signal or delay before broadcasting. Meta events go through immediately."""
        # Always let game_start, round_start, game_end through without blocking
        if event.event_type in ("game_start", "round_start", "game_end", "error"):
            return
        if not self._step_event.is_set():
            await self._step_event.wait()
            self._step_event.clear()
        elif self._delay > 0:
            await asyncio.sleep(self._delay)

    async def on_event(self, event: GameEvent):
        await self._wait_step(event)
        await self.broadcast({
            "type": event.event_type,
            "round": event.round,
            "phase": event.phase,
            "actor": event.actor_id,
            "role": event.role,
            "target": event.target_id,
            "content": event.content,
            "extra": event.extra,
        })

    @property
    def has_connections(self) -> bool:
        return len(self._connections) > 0


manager = ConnectionManager()
current_game_task: asyncio.Task | None = None


async def run_game(mode: str):
    factories = LLM_FACTORIES if mode == "llm" else RULE_FACTORIES
    logger = GameLogger(log_dir="logs", to_console=False)
    game = WerewolfGame(
        factories,
        logger=logger,
        on_event=manager.on_event,
    )
    result = await game.run()
    return result


@app.get("/api/health")
async def health():
    return {"status": "ok", "viewers": len(manager._connections)}


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await manager.connect(ws)
    try:
        while True:
            data = await ws.receive_json()
            action = data.get("action")
            if action == "start_game":
                mode = data.get("mode", "rule")
                speed = data.get("speed", "normal")
                manager.set_speed(speed)
                global current_game_task
                if current_game_task and not current_game_task.done():
                    current_game_task.cancel()
                current_game_task = asyncio.create_task(run_game_in_background(mode))
            elif action == "next":
                manager.next_step()
            elif action == "set_speed":
                manager.set_speed(data.get("speed", "normal"))
            elif action == "stop_game":
                if current_game_task and not current_game_task.done():
                    current_game_task.cancel()
    except WebSocketDisconnect:
        manager.disconnect(ws)
    except Exception:
        manager.disconnect(ws)


async def run_game_in_background(mode: str):
    try:
        await run_game(mode)
    except asyncio.CancelledError:
        pass
    except Exception as e:
        await manager.broadcast({"type": "error", "content": str(e)})


FRONTEND_DIR = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
if FRONTEND_DIR.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIR / "assets"), name="assets")

    @app.get("/")
    async def serve_frontend():
        return FileResponse(FRONTEND_DIR / "index.html", media_type="text/html; charset=utf-8")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
