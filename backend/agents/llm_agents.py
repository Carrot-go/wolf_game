"""LLM-powered agent variants.

Each class extends the corresponding rule-based agent and overrides
speak() and vote() to use LLM for natural language decision-making.
Night actions (act()) remain rule-based for reliability.
"""

from __future__ import annotations

from backend.agents.werewolf import WerewolfAgent
from backend.agents.seer import SeerAgent
from backend.agents.witch import WitchAgent
from backend.agents.hunter import HunterAgent
from backend.agents.guard import GuardAgent
from backend.agents.villager import VillagerAgent
from backend.agents.llm import LLMAgentMixin


class LLMWerewolfAgent(LLMAgentMixin, WerewolfAgent):
    role_name = "werewolf"


class LLMSeerAgent(LLMAgentMixin, SeerAgent):
    role_name = "seer"


class LLMWitchAgent(LLMAgentMixin, WitchAgent):
    role_name = "witch"


class LLMHunterAgent(LLMAgentMixin, HunterAgent):
    role_name = "hunter"


class LLMGuardAgent(LLMAgentMixin, GuardAgent):
    role_name = "guard"


class LLMVillagerAgent(LLMAgentMixin, VillagerAgent):
    role_name = "villager"


# Factory mapping matching the rule-based ROLE_FACTORIES pattern
LLM_ROLE_FACTORIES = {
    "werewolf": lambda pid: LLMWerewolfAgent(),
    "seer": lambda pid: LLMSeerAgent(),
    "witch": lambda pid: LLMWitchAgent(),
    "hunter": lambda pid: LLMHunterAgent(),
    "guard": lambda pid: LLMGuardAgent(),
    "villager": lambda pid: LLMVillagerAgent(),
}
