import pytest
from devdb.crew import Crew
from devdb.custody import DeviceWorld, custody_world


@pytest.fixture
def world(database, clock):
    yield from custody_world(database, clock)


@pytest.fixture
def crew(world: DeviceWorld) -> Crew:
    return Crew(world)
