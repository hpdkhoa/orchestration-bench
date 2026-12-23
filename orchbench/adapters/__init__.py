"""The adapters that ship with the test. A product adds its own file here or passes
`module:Class` to the command line."""
from __future__ import annotations

import importlib

BUILT_IN = {"mock": "orchbench.adapters.mock:MockAdapter",
            "agent-dashboard": "orchbench.adapters.agent_dashboard:AgentDashboardAdapter"}


def load(name: str, **options):
    module, _, cls = BUILT_IN.get(name, name).partition(":")
    return getattr(importlib.import_module(module), cls)(**options)
