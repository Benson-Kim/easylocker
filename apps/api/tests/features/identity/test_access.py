import re
from collections.abc import Iterator

import pytest
from devdb.identity import done
from fastapi import APIRouter
from fastapi.dependencies.models import Dependant
from fastapi.routing import APIRoute

from app.features.identity.domain.roles import RULES, OrganisationKind, Role, access_of
from app.main import FEATURE_ROUTERS
from app.shared.access import Permission
from app.shared.http.access import BUYER, DEVICE, PROVIDER, PUBLIC, SIGNED_IN, access_rule

ROUTES = {
    "POST /sign-in/password": PUBLIC,
    "POST /sign-in/code-requests": PUBLIC,
    "POST /sign-in/code": PUBLIC,
    "GET /session": SIGNED_IN,
    "PUT /session/organisation": SIGNED_IN,
    "POST /session/sign-out": SIGNED_IN,
    "POST /session/sign-out-everywhere": SIGNED_IN,
    "PUT /account/password-sign-in": SIGNED_IN,
    "POST /invitations/{invitation_id}/accept": SIGNED_IN,
    "POST /invitations/{invitation_id}/decline": SIGNED_IN,
    "POST /organisations": SIGNED_IN,
    "GET /organisations/{organisation_id}": "organisations.read",
    "PATCH /organisations/{organisation_id}": "organisations.update",
    "GET /organisations/{organisation_id}/members": "users.read",
    "POST /organisations/{organisation_id}/members": "users.manage",
    "PUT /organisations/{organisation_id}/members/{member_id}/role": "users.manage",
    "POST /organisations/{organisation_id}/members/{member_id}/remove": "users.manage",
    "GET /staff": "staff.approve",
    "GET /staff/{person_id}": "staff.approve",
    "GET /staff/{person_id}/history": "staff.approve",
    "GET /staff-conflicts": "staff.manage",
    "GET /staff-notices": "staff.approve",
    "POST /staff-notices/{notice_id}/seen": "staff.approve",
    "POST /staff-requests": "staff.manage",
    "GET /staff-requests": "staff.approve",
    "GET /staff-requests/{request_id}": "staff.approve",
    "POST /staff-requests/{request_id}/approve": "staff.approve",
    "POST /staff-requests/{request_id}/decline": "staff.approve",
    "GET /compliance-papers": "compliance.read",
    "POST /compliance-papers": "compliance.manage",
    "GET /compliance-papers/{paper_id}": "compliance.read",
    "POST /compliance-papers/{paper_id}/check": "compliance.manage",
    "POST /compliance-papers/{paper_id}/confirm": "compliance.manage",
    "POST /compliance-papers/{paper_id}/refuse": "compliance.manage",
    "POST /compliance-papers/{paper_id}/withdraw": "compliance.manage",
    "PUT /compliance-papers/{paper_id}/owner": "compliance.manage",
    "GET /compliance-needs/{subject_kind}/{subject_id}": "compliance.read",
    "GET /sellers": "organisations.review",
    "GET /sellers/{organisation_id}": "organisations.review",
    "POST /sellers/{organisation_id}/approve": "organisations.review",
    "POST /sellers/{organisation_id}/reject": "organisations.review",
    "POST /sellers/{organisation_id}/suspend": "organisations.suspend",
    "POST /sellers/{organisation_id}/reinstate": "organisations.suspend",
    "POST /sellers/{organisation_id}/documents/{document_id}/accept": "organisations.review",
    "POST /sellers/{organisation_id}/documents/{document_id}/reject": "organisations.review",
    "GET /terms/in-force": PUBLIC,
    "GET /terms/coming": PUBLIC,
    "GET /terms/published/{terms_id}": PUBLIC,
    "GET /terms/standing": SIGNED_IN,
    "GET /terms/acceptances": "parcels.read",
    "POST /terms/{terms_id}/agree": "organisations.update",
    "GET /terms": "terms.read",
    "GET /terms/{terms_id}": "terms.read",
    "POST /terms": "terms.manage",
    "POST /terms/{terms_id}/publish": "terms.manage",
    "POST /terms/{terms_id}/withdraw": "terms.manage",
    "POST /own-claims": "claims.file",
    "GET /own-claims": "claims.file",
    "POST /own-claims/{claim_id}/objection": "claims.file",
    "GET /claims": "claims.read",
    "GET /claims/{claim_id}": "claims.read",
    "POST /claims": "claims.prepare",
    "POST /claims/incident": "claims.prepare",
    "POST /claims/{claim_id}/papers": "claims.prepare",
    "POST /claims/{claim_id}/prepare": "claims.prepare",
    "POST /claims/{claim_id}/send-back": "claims.decide_grave",
    "POST /claims/{claim_id}/decide": "claims.decide_grave",
    "POST /claims/{claim_id}/objection": "claims.prepare",
    "POST /claims/{claim_id}/close": "claims.prepare",
    "POST /claims/{claim_id}/looked": "claims.decide_grave",
    "POST /claims/{claim_id}/paid": "claims.pay",
    "GET /holds": "holds.manage",
    "GET /holds/{hold_id}": "holds.manage",
    "POST /holds": "holds.manage",
    "POST /holds/{hold_id}/agree": "holds.manage",
    "POST /holds/{hold_id}/decline": "holds.manage",
    "POST /holds/{hold_id}/review": "holds.manage",
    "POST /holds/{hold_id}/ask-to-lift": "holds.manage",
    "POST /holds/{hold_id}/ask-to-hand-over": "holds.manage",
    "POST /holds/{hold_id}/take-back": "holds.manage",
    "POST /holds/{hold_id}/agree-way-out": "holds.decide",
    "POST /holds/{hold_id}/tell": "holds.decide",
    "GET /parcels": "parcels.read",
    "POST /parcels": "parcels.book",
    "GET /parcels/{parcel_id}": "parcels.read",
    "GET /parcels/{parcel_id}/recipient-contact": "parcels.read",
    "POST /parcels/{parcel_id}/cancel": "parcels.cancel",
    "POST /parcels/{parcel_id}/return": "parcels.return",
    "POST /parcels/{parcel_id}/return/not-asked": "parcels.return",
    "POST /parcels/{parcel_id}/collect-here": "parcels.redirect",
    "POST /parcels/{parcel_id}/rider": "parcels.dispatch",
    "POST /parcels/{parcel_id}/place": "parcels.book",
    "GET /locations/{location_id}/parcels": "locations.operate",
    "PUT /locations/{location_id}/parcels/{parcel_id}/shelf": "locations.operate",
    "POST /locations/{location_id}/parcels/{parcel_id}/found": "locations.operate",
    "POST /locations/{location_id}/reports": "locations.operate",
    "GET /counter-reports": "custody_exceptions.read",
    "GET /visits": "visits.read",
    "GET /visits/{visit_id}": "visits.read",
    "POST /visits/{visit_id}/decide": "visits.decide",
    "GET /visit-terms": "visits.read",
    "GET /pay-on-delivery": "parcels.read",
    "GET /pay-on-delivery/till": "parcels.book",
    "PUT /pay-on-delivery/till": "organisations.update",
    "GET /pay-on-delivery/{parcel_id}": "parcels.read",
    "POST /pay-on-delivery/{parcel_id}/confirm": "pay_on_delivery.answer",
    "POST /pay-on-delivery/{parcel_id}/dispute": "pay_on_delivery.answer",
    "POST /pay-on-delivery/{parcel_id}/waive": "pay_on_delivery.answer",
    "POST /pay-on-delivery/{parcel_id}/repaid": "pay_on_delivery.answer",
    "POST /pay-on-delivery/{parcel_id}/settle": "pay_on_delivery.settle",
    "GET /refused-goods": "parcels.book",
    "GET /collection-address": "parcels.book",
    "PUT /collection-address": "organisations.update",
    "GET /seller-limits/{seller_id}": "seller_limits.manage",
    "PUT /seller-limits/{seller_id}": "seller_limits.manage",
    "GET /recipients": "recipients.read",
    "POST /recipients": "recipients.manage",
    "GET /recipients/{recipient_id}": "recipients.read",
    "PATCH /recipients/{recipient_id}": "recipients.manage",
    "POST /addresses": "recipients.manage",
    "GET /settings": "settings.read",
    "GET /settings/{name}": "settings.read",
    "GET /settings/{name}/history": "settings.read",
    "PUT /settings/{name}": "settings.manage",
    "POST /setting-requests": "settings.manage",
    "GET /setting-requests": "settings.read",
    "GET /setting-requests/{request_id}": "settings.read",
    "POST /setting-requests/{request_id}/approve": "settings.manage",
    "POST /setting-requests/{request_id}/decline": "settings.manage",
    "POST /locations": "locations.manage",
    "GET /locations": "locations.read",
    "GET /locations/{location_id}": "locations.read",
    "PATCH /locations/{location_id}": "locations.manage",
    "GET /locations/{location_id}/opening-hours": "locations.read",
    "PUT /locations/{location_id}/opening-hours": "locations.manage",
    "GET /locations/{location_id}/terms": "locations.read",
    "PUT /locations/{location_id}/terms": "point_terms.manage",
    "POST /locations/{location_id}/activate": "locations.activate",
    "POST /locations/{location_id}/activation-requests": "locations.activate",
    "GET /activation-requests": "locations.activate",
    "GET /activation-requests/{request_id}": "locations.activate",
    "POST /activation-requests/{request_id}/approve": "locations.activate",
    "POST /activation-requests/{request_id}/decline": "locations.activate",
    "GET /areas": SIGNED_IN,
    "POST /locations/{location_id}/report-fault": "locations.maintain",
    "POST /locations/{location_id}/clear-fault": "locations.maintain",
    "GET /destinations": "parcels.book",
    "GET /locations/{location_id}/occupancy": "locations.read",
    "GET /locations/{location_id}/holds": "locations.read",
    "POST /locations/{location_id}/drain": "locations.operate",
    "GET /quotes": "parcels.book",
    "POST /rate-cards": "rate_cards.manage",
    "GET /rate-cards": "rate_cards.read",
    "GET /rate-cards/published": "parcels.book",
    "GET /rate-cards/published/{card_id}": "parcels.book",
    "GET /rate-cards/{card_id}": "rate_cards.read",
    "PUT /rate-cards/{card_id}": "rate_cards.manage",
    "POST /rate-cards/{card_id}/publish": "rate_cards.manage",
    "POST /rate-cards/{card_id}/retire": "rate_cards.manage",
    "POST /devices": "devices.pair",
    "GET /devices": "devices.read",
    "GET /devices/{device_id}": "devices.read",
    "POST /devices/{device_id}/approve": "devices.manage",
    "POST /devices/{device_id}/suspend": "devices.manage",
    "POST /devices/{device_id}/reactivate": "devices.manage",
    "POST /devices/{device_id}/revoke": "devices.manage",
    "POST /device-events": DEVICE,
    "POST /device-grants": DEVICE,
    "POST /device-hand-ons": DEVICE,
    "POST /device-outcomes": DEVICE,
    "POST /pay-on-delivery/pay-to": DEVICE,
    "POST /locations/{location_id}/terms/approve": "point_terms.manage",
    "POST /locations/{location_id}/terms/withdraw": "point_terms.manage",
    "GET /custody-exceptions/{exception_id}/calls": "custody_exceptions.resolve",
    "GET /account/emergency-contact": SIGNED_IN,
    "PUT /account/emergency-contact": SIGNED_IN,
    "POST /devices/{device_id}/close-gap": "device_events.review",
    "GET /custody-exceptions": "custody_exceptions.read",
    "GET /custody-exceptions/{exception_id}": "custody_exceptions.read",
    "POST /custody-exceptions/{exception_id}/review": "custody_exceptions.resolve",
    "POST /parcels/{parcel_id}/refusal-denied": "custody_exceptions.resolve",
    "POST /custody-exceptions/{exception_id}/escalate": "custody_exceptions.resolve",
    "POST /custody-exceptions/{exception_id}/resolve": "custody_exceptions.resolve",
    "POST /custody-corrections": "custody_exceptions.resolve",
    "GET /custody-corrections/{correction_id}": "custody_exceptions.read",
    "POST /custody-corrections/{correction_id}/apply": "custody_exceptions.resolve",
    "POST /custody-corrections/{correction_id}/objection": SIGNED_IN,
    "GET /account/corrections": SIGNED_IN,
    "GET /parcels/{parcel_id}/receipt": "custody_exceptions.read",
    "POST /approvals": "approvals.decide",
    "GET /approvals": "approvals.decide",
    "GET /approvals/{approval_id}": "approvals.decide",
    "POST /approvals/{approval_id}/approve": "approvals.decide",
    "POST /approvals/{approval_id}/decline": "approvals.decide",
    "POST /my-parcel/open": PUBLIC,
    "POST /my-parcel/link": PUBLIC,
    "POST /my-parcel/leave": PUBLIC,
    "GET /my-parcel": PUBLIC,
    "POST /my-parcel/digits": BUYER,
    "GET /my-parcel/glimpse": BUYER,
    "GET /my-parcel/parcel": BUYER,
    "POST /my-parcel/accept": BUYER,
    "POST /my-parcel/not-refused": BUYER,
    "GET /my-parcel/code": BUYER,
    "POST /my-parcel/code": BUYER,
    "POST /my-parcel/phone-checks": BUYER,
    "POST /my-parcel/phone-checks/answer": BUYER,
    "POST /my-parcel/refuse": BUYER,
    "GET /my-parcel/collector": BUYER,
    "POST /my-parcel/collector": BUYER,
    "POST /my-parcel/collector/remove": BUYER,
    "GET /my-parcel/more-time": BUYER,
    "POST /my-parcel/more-time": BUYER,
    "GET /my-parcel/payment": BUYER,
    "POST /my-parcel/payment/said-paid": BUYER,
    "GET /my-parcel/messages": BUYER,
    "GET /my-parcel/preferences": BUYER,
    "POST /my-parcel/preferences": BUYER,
    "POST /my-parcel/phone-checks/locked-number": PUBLIC,
    "POST /my-parcel/phone-checks/locked-number/answer": PUBLIC,
    "POST /parcels/{parcel_id}/buyer-links": "parcels.book",
    "GET /parcels/{parcel_id}/access-grants": "access_grants.manage",
    "POST /access-grants/{grant_id}/resend": "access_grants.manage",
    "POST /access-grants/{grant_id}/replace": "access_grants.manage",
    "POST /parcels/{parcel_id}/collect-code/resend": "access_grants.resend_own",
    "GET /parcels/{parcel_id}/messages": "messages.read",
    "GET /messages": "messages.read",
    "GET /messages/summary": "messages.read",
    "POST /message-reports/{provider}/{secret}": PROVIDER,
    "GET /recipient/contact": PUBLIC,
}
"""Who may call each route. A new route is added here, so its rule is a decision someone made."""

GUARDED = [
    route
    for route, rule in ROUTES.items()
    if rule not in {PUBLIC, SIGNED_IN, DEVICE, PROVIDER, BUYER}
]


def rules_of(dependant: Dependant) -> Iterator[str]:
    rule = access_rule(dependant.call)
    if rule is not None:
        yield rule
    for needed in dependant.dependencies:
        yield from rules_of(needed)


def routes_in(router: APIRouter) -> Iterator[APIRoute]:
    probe = APIRouter()
    probe.include_router(router)
    waiting = list(probe.routes)
    while waiting:
        route = waiting.pop()
        if isinstance(route, APIRoute):
            yield route
        elif hasattr(route, "effective_route_contexts"):
            yield from route.effective_route_contexts()
        else:
            waiting += getattr(route, "routes", [])


def test_route_policy_matrix() -> None:
    found = {
        f"{method} {route.path}": list(rules_of(route.dependant))
        for router in FEATURE_ROUTERS
        for route in routes_in(router)
        for method in route.methods
    }
    assert found == {route: [rule] for route, rule in ROUTES.items()}


def path_for(route: str, person) -> tuple[str, str]:
    method, path = route.split(" ")
    unknown = "00000000-0000-4000-8000-000000000000"
    path = path.replace("{organisation_id}", person.organisation_id)
    return method, re.sub(r"\{\w+\}", unknown, path)


def test_nobody_gets_in_without_signing_in(service, admin) -> None:
    """A provider that is not one finds nothing at its address."""
    for route in (route for route, rule in ROUTES.items() if rule not in {PUBLIC, PROVIDER}):
        method, path = path_for(route, admin)
        for token in (None, "x" * 43):
            response = service.send(method, path, {} if method != "GET" else None, token=token)
            assert response.status_code == 401, route


@pytest.fixture
def cast(service, admin, seller):
    """One person for each role that can be reached through the routes, by role."""
    people = {
        role: service.join(admin, role) for role in ("operations", "support", "finance", "rider")
    }
    people["maintenance"] = service.join(admin, "maintenance")
    people["seller_staff"] = service.join(seller, "seller_staff")
    return {"system_admin": admin, "seller_admin": seller, **people}


def test_each_role_reaches_exactly_the_routes_its_permissions_name(service, cast) -> None:
    for role, person in cast.items():
        held = {permission.value for permission in RULES[Role(role)].permissions}
        for route in GUARDED:
            method, path = path_for(route, person)
            response = service.send(
                method, path, {} if method != "GET" else None, token=person.token
            )
            allowed = ROUTES[route] in held
            assert (response.status_code != 403) is allowed, (role, route, response.text)
            if not allowed:
                error = response.json()["error"]
                assert error["code"] == "missing_permission"
                assert error["given_by_role"] in {"system_admin", "seller_admin"}
                assert len(error["reference"].replace(" ", "")) == 8


def test_a_refusal_names_a_role_and_never_a_person(service, seller) -> None:
    staff = service.join(seller, "seller_staff")
    response = staff.get(seller.members)
    error = response.json()["error"]
    assert (response.status_code, error["given_by_role"]) == (403, "seller_admin")
    owner = seller.session()["person"]
    for private in (owner["full_name"], owner["phone"], owner["id"]):
        assert private not in response.text


def test_the_session_lists_what_the_server_enforces(cast) -> None:
    for role, person in cast.items():
        expected = sorted(permission.value for permission in RULES[Role(role)].permissions)
        assert person.session()["permissions"] == expected, role


def test_all_ten_roles_have_rules_and_the_database_knows_them(query) -> None:
    assert len(Role) == 10
    assert set(RULES) == set(Role)
    assert query("SELECT key FROM role ORDER BY key") == sorted((role.value,) for role in Role)


def test_the_database_places_roles_as_the_code_does(query) -> None:
    placed = query(
        "SELECT key, organisation_kind FROM role_placement JOIN role ON role.id = role_id"
    )
    assert sorted(placed) == sorted(
        (role.value, kind.value) for role, rule in RULES.items() for kind in rule.placements
    )


def test_every_permission_is_held_by_someone() -> None:
    held = set().union(*(rule.permissions for rule in RULES.values()))
    assert held == set(Permission)


@pytest.mark.parametrize("role", list(Role))
def test_only_the_operators_staff_reach_every_organisation(role) -> None:
    rule = RULES[role]
    assert not rule.spans or rule.placements == {OrganisationKind.OPERATOR}
    for kind in rule.placements:
        access = access_of([role], kind)
        assert bool(access.everywhere) is rule.spans
        assert bool(access.own) is not rule.spans


def test_roles_add_up(service, seller) -> None:
    helper = service.join(seller, "seller_staff")
    body = {"full_name": "Helper", "phone": helper.phone, "role": "seller_admin"}
    done(seller.send("POST", seller.members, body))
    both = RULES[Role.SELLER_STAFF].permissions | RULES[Role.SELLER_ADMIN].permissions
    assert helper.session()["permissions"] == sorted(permission.value for permission in both)
