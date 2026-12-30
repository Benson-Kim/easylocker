from uuid import uuid4

from devdb.places import Places
from fastapi.routing import APIRoute

from app.features.capacity.router import router as capacity
from app.features.locations.router import router as locations
from app.features.pricing.router import router as pricing
from app.features.settings.router import router as settings


def test_every_route_refuses_a_person_without_permissions(places: Places) -> None:
    nobody = places.person()
    routes = [
        (method, route.path)
        for router in (settings, locations, capacity, pricing)
        for route in router.routes
        if isinstance(route, APIRoute)
        for method in route.methods
    ]

    answers = {
        (method, path): nobody.send(
            method,
            path.replace("{location_id}", str(uuid4()))
            .replace("{card_id}", str(uuid4()))
            .replace("{name}", "pricing.currency"),
            {},
        ).status_code
        for method, path in routes
    }

    assert len(answers) > 25
    assert set(answers.values()) == {403}, answers
