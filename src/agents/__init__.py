"""
Agent definitions and orchestration.

Primary export: ``ContractorAgent`` (follows Froq's DockerAgent pattern).
"""

from src.agents.contractor_agent import ContractorAgent, create_contractor_agent
from src.agents.subagents import CONTRACTOR_AGENT, DEFAULT_SUBAGENTS

__all__ = [
    "ContractorAgent",
    "create_contractor_agent",
    "CONTRACTOR_AGENT",
    "DEFAULT_SUBAGENTS",
]
