from collections.abc import Mapping
from types import MappingProxyType

from device_sim.scenarios.base import Scenario, ScenarioRun
from device_sim.scenarios.locker import LOCKER_SCENARIOS
from device_sim.scenarios.rule_outcomes import RULE_SCENARIOS
from device_sim.scenarios.sync import SYNC_SCENARIOS
from device_sim.scenarios.worked_examples import WORKED_EXAMPLES

SCENARIOS: Mapping[str, Scenario] = MappingProxyType(
    {
        scenario.name: scenario
        for scenario in (
            *WORKED_EXAMPLES,
            *RULE_SCENARIOS,
            *SYNC_SCENARIOS,
            *LOCKER_SCENARIOS,
        )
    }
)

__all__ = ["SCENARIOS", "Scenario", "ScenarioRun"]
