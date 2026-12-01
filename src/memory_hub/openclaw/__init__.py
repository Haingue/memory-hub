"""
Intégration OpenClaw pour Memory Hub.

Ce module contient le skill OpenClaw qui permet à un agent
d'interagir avec Memory Hub.
"""

from memory_hub.openclaw.skill import IMemoryHubSkill, MemoryHubSkill

__all__ = [
    "IMemoryHubSkill",
    "MemoryHubSkill",
]
