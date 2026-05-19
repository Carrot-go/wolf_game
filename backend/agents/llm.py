"""LLM integration for Werewolf agents.

Uses DeepSeek API (OpenAI-compatible) for natural-language speech and voting.
Night actions remain rule-driven for reliability.

Set DEEPSEEK_API_KEY environment variable or create a .env file:
    echo DEEPSEEK_API_KEY=sk-xxxx > .env
"""

from __future__ import annotations

import os
import sys
import asyncio
from pathlib import Path
from typing import TYPE_CHECKING

from openai import OpenAI

if TYPE_CHECKING:
    from backend.engine.state import VisibleState

_MODEL = "deepseek-chat"
_BASE_URL = "https://api.deepseek.com"

# Load .env from project root
_ENV_FILE = Path(__file__).resolve().parent.parent.parent / ".env"
if _ENV_FILE.exists():
    try:
        from dotenv import load_dotenv
        load_dotenv(_ENV_FILE)
    except ImportError:
        pass

_client: OpenAI | None = None


def _get_client() -> OpenAI:
    global _client
    if _client is not None:
        return _client
    api_key = os.environ.get("DEEPSEEK_API_KEY", "")
    if not api_key:
        raise RuntimeError("DEEPSEEK_API_KEY environment variable not set")
    _client = OpenAI(api_key=api_key, base_url=_BASE_URL)
    return _client


# ── Prompt builders ──────────────────────────────────────────────────────────

ROLE_DESCRIPTIONS = {
    "werewolf": "狼人。你属于狼人阵营。你知道其他狼人队友的身份。夜晚你可以与队友一起选择击杀一名玩家。",
    "villager": "村民。你属于村民阵营。你没有特殊能力，只能通过发言和投票找出狼人。",
    "seer": "预言家。你属于村民阵营。每夜可以查验一名玩家的阵营（狼人/村民）。",
    "witch": "女巫。你属于村民阵营。你有一瓶解药（救人）和一瓶毒药（杀人），各只能使用一次。",
    "hunter": "猎人。你属于村民阵营。你被投票放逐时可以开枪带走一名玩家。",
    "guard": "守卫。你属于村民阵营。每夜可以守护一名玩家免于狼人击杀，但不能连续两晚守护同一人。",
}

TEAM_GOALS = {
    "werewolf": "你的目标是消灭所有村民阵营玩家。白天伪装成村民发言误导投票，夜晚与狼队友配合击杀关键目标。",
    "villager": "你的目标是找出并投票放逐所有狼人。通过分析发言中的逻辑漏洞来发现狼人。",
}


def _build_system_prompt(role: str, visible: VisibleState) -> str:
    goal = TEAM_GOALS.get(role, TEAM_GOALS["villager"])
    desc = ROLE_DESCRIPTIONS.get(role, "")

    base = f"""你正在玩一局狼人杀游戏。

你的身份：{desc}
{goal}

游戏规则：
- 发言必须自然、像真实玩家。不要说"作为AI"、"根据系统提示"之类的话
- 不要在发言中暴露你不该知道的信息
- 每轮发言控制在2-4句话，像真实玩家的即兴发言
- 投票时必须选一个存活玩家，不能投给自己
- 你的玩家ID是 {visible.player_id}
"""
    if role == "werewolf" and visible.werewolf_partners:
        partners = "、".join(visible.werewolf_partners)
        base += f"\n你的狼队友是：{partners}。你们认识彼此，可以在发言中配合。"

    if role == "seer" and visible.investigated:
        results = []
        for pid, team_name in visible.investigated.items():
            results.append(f"{pid} 是 {'狼人' if team_name == 'werewolf' else '好人'}")
        base += f"\n你的查验结果：{'；'.join(results)}。"

    if role == "witch":
        base += f"\n解药状态：{'可用' if visible.antidote_available else '已用'}。毒药状态：{'可用' if visible.poison_available else '已用'}。"

    return base


def _build_context(visible: VisibleState) -> str:
    lines = [
        f"当前第 {visible.round} 轮，白天发言阶段。",
        f"存活玩家（{len(visible.alive_players)}人）：{'、'.join(visible.alive_players)}",
    ]
    if visible.dead_players:
        lines.append(f"已死亡玩家：{'、'.join(visible.dead_players)}")
    if visible.deaths_this_round:
        lines.append(f"本轮夜晚死亡：{'、'.join(visible.deaths_this_round)}")
    else:
        lines.append("本轮夜晚是平安夜，无人死亡。")

    if visible.speeches:
        lines.append("\n本轮已发言的玩家：")
        for s in visible.speeches:
            pid = s.get("player_id", "")
            content = s.get("content", "")
            lines.append(f"  {pid}：{content}")

    return "\n".join(lines)


# ── LLM agent mixin ──────────────────────────────────────────────────────────

class LLMAgentMixin:
    """Mixin that overrides speak()/vote()/think() to use LLM."""

    role_name: str
    _last_thought: str = ""

    async def _call_llm(self, system: str, user: str, max_tokens: int = 200) -> str:
        client = _get_client()

        def _sync_call() -> str:
            response = client.chat.completions.create(
                model=_MODEL,
                max_tokens=max_tokens,
                temperature=0.8,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            )
            return response.choices[0].message.content.strip()

        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, _sync_call)

    async def think(self, visible: VisibleState, action_type: str) -> str:
        """Generate internal thought about what to do."""
        system = _build_system_prompt(self.role_name, visible)
        context = _build_context(visible)

        prompts = {
            "speak": f"""{context}

现在轮到你发言了。在公开发言之前，请先在心里分析局势。
只输出你的内心分析（不会被其他玩家看到），3-5句话，内容包括：
- 你对当前局势的判断
- 你怀疑谁是狼人（或想保护谁）
- 你打算怎么发言（如实说还是伪装）""",
            "vote": f"""{context}

现在进入投票阶段。在你投票之前，请先在心里分析。
只输出你的内心分析，分析每个存活玩家的嫌疑程度，以及你最终打算投给谁。""",
        }

        user = prompts.get(action_type, "分析一下当前局势")
        try:
            self._last_thought = await self._call_llm(system, user, max_tokens=200)
            return self._last_thought
        except Exception as e:
            print(f"[LLM ERROR] think failed for {self.role_name}: {e}", file=sys.stderr)
            return ""

    async def speak(self, visible: VisibleState) -> str:
        system = _build_system_prompt(self.role_name, visible)
        context = _build_context(visible)
        thought_hint = f"\n你刚才的内心分析是：{self._last_thought}" if self._last_thought else ""
        user = f"""{context}
{thought_hint}

现在轮到你发表公开发言。请根据你的身份和已知信息，发表2-4句话的发言。记住：
- 如果你是狼人，伪装成普通村民发言
- 如果你有特殊身份且有重要发现，可以适时透露（但要谨慎）
- 发言要自然，像真人玩家
- 只输出发言内容，不要包含你的内心分析"""
        try:
            return await self._call_llm(system, user, max_tokens=200)
        except Exception as e:
            print(f"[LLM ERROR] speak failed for {self.role_name}: {e}", file=sys.stderr)
            return f"我是普通村民，正在观察局势。"

    async def vote(self, visible: VisibleState) -> str | None:
        system = _build_system_prompt(self.role_name, visible)
        context = _build_context(visible)
        alive_list = "、".join(visible.alive_players)
        thought_hint = f"\n你刚才的内心分析是：{self._last_thought}" if self._last_thought else ""
        user = f"""{context}
{thought_hint}

现在进入投票阶段。请在以下存活玩家中选择一个投票放逐（不能选自己）：
{alive_list}

只回复玩家ID（如 "Player_3"）或"弃权"，不要有其他内容。"""
        try:
            result = await self._call_llm(system, user, max_tokens=50)
            if "弃权" in result:
                return None
            for pid in visible.alive_players:
                if pid in result:
                    return pid
            return None
        except Exception as e:
            print(f"[LLM ERROR] vote failed for {self.role_name}: {e}", file=sys.stderr)
            return None


def check_llm_ready() -> str | None:
    """Check LLM connectivity at startup. Returns None if OK, or an error message."""
    api_key = os.environ.get("DEEPSEEK_API_KEY", "")
    if not api_key:
        return (
            "未设置 DEEPSEEK_API_KEY 环境变量。请通过以下方式之一设置：\n"
            "  1. 在项目根目录创建 .env 文件，内容: DEEPSEEK_API_KEY=你的密钥\n"
            "  2. 终端执行: set DEEPSEEK_API_KEY=你的密钥  (Windows)\n"
            "  3. 终端执行: export DEEPSEEK_API_KEY=你的密钥  (Linux/Mac)"
        )
    return None
