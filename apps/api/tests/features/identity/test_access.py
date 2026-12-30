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
from app.shared.http.access import DEVICE, PROVIDER, PUBLIC, SIGNED_IN, access_rule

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
    "GET /sellers": "organisations.review",
    "GET /sellers/{organisation_id}": "organisations.review",
    "POST /sellers/{organisation_id}/approve": "organisations.review",
    "POST /sellers/{organisation_id}/reject": "organisations.review",
    "POST /sellers/{organisation_id}/suspend": "organisations.suspend",
    "POST /sellers/{organisation_id}/reinstate": "organisations.suspend",
    "POST /sellers/{organisation_id}/documents/{document_id}/accept": "organisations.review",
    "POST /sellers/{organisation_id}/documents/{document_id}/reject": "organisations.review",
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
    "POST /pay-on-delivery/pay-to": DEVICE,
    "POST /payment-reports/{secret}/{kind}": PROVIDER,
    "GET /fees/due": "fees.read",
    "GET /fee-bills": "fees.read",
    "GET /fee-bills/{bill_id}": "fees.read",
    "POST /fee-bills": "fees.pay",
    "POST /fee-bills/{bill_id}/prompts": "fees.pay",
    "GET /finance/summary": "payments.read",
    "GET /finance/cases": "payments.read",
    "GET /finance/received": "payments.read",
    "POST /finance/received/{received_id}/assign": "payments.settle",
    "POST /finance/cases/{case_id}/ask-again": "payments.settle",
    "POST /finance/cases/{case_id}/accept": "payments.settle",
    "POST /finance/cases/{case_id}/give-back": "payments.settle",
    "POST /finance/received/{received_id}/give-back": "payments.settle",
    "POST /finance/parcels/{parcel_id}/give-back": "payments.settle",
    "GET /finance/refunds": "payments.read",
    "GET /finance/receipts": "payments.read",
    "GET /finance/ledger/{month}": "payments.read",
    "GET /finance/portal-statements": "payments.read",
    "POST /finance/portal-statements": "payments.settle",
    "GET /payout-number": "seller_money.read",
    "PUT /payout-number": "organisations.update",
    "GET /finance/payouts": "payments.read",
    "GET /finance/payouts/{payout_id}/payee": "payouts.send",
    "POST /finance/claims/{claim_id}/payouts": "payouts.send",
    "POST /finance/payouts/{payout_id}/approve": "payouts.send",
    "POST /finance/payouts/{payout_id}/decline": "payouts.send",
    "POST /finance/payouts/{payout_id}/sent": "payouts.send",
    "GET /finance/matches": "payments.read",
    "GET /finance/differences": "payments.read",
    "GET /finance/differences/summary": "payments.read",
    "POST /finance/differences/{difference_id}/finding": "payments.settle",
    "GET /fee-statements/{month}": "fees.read",
    "GET /fee-statements/{month}/lines": "fees.read",
    "GET /finance/refunds/{refund_id}/payer": "payments.settle",
    "POST /finance/refunds/{refund_id}/approve": "payments.settle",
    "POST /finance/refunds/{refund_id}/decline": "payments.settle",
    "POST /finance/refunds/{refund_id}/returned": "payments.settle",
    "POST /locations/{location_id}/terms/approve": "point_terms.manage",
    "POST /locations/{location_id}/terms/withdraw": "point_terms.manage",
    "GET /custody-exceptions/{exception_id}/calls": "custody_exceptions.resolve",
    "GET /account/emergency-contact": SIGNED_IN,
    "PUT /account/emergency-contact": SIGNED_IN,
    "POST /devices/{device_id}/close-gap": "device_events.review",
    "GET /custody-exceptions": "custody_exceptions.read",
    "GET /custody-exceptions/{exception_id}": "custody_exceptions.read",
    "POST /custody-exceptions/{exception_id}/review": "custody_exceptions.resolve",
    "POST /custody-exceptions/{exception_id}/escalate": "custody_exceptions.resolve",
    "POST /custody-exceptions/{exception_id}/resolve": "custody_exceptions.resolve",
    "POST /custody-corrections": "custody_exceptions.resolve",
    "GET /custody-corrections/{correction_id}": "custody_exceptions.read",
    "POST /custody-corrections/{correction_id}/apply": "custody_exceptions.resolve",
    "POST /custody-corrections/{correction_id}/objection": SIGNED_IN,
    "GET /account/corrections": SIGNED_IN,
    "POST /approvals": "approvals.decide",
    "GET /approvals": "approvals.decide",
    "GET /approvals/{approval_id}": "approvals.decide",
    "POST /approvals/{approval_id}/approve": "approvals.decide",
    "POST /approvals/{approval_id}/decline": "approvals.decide",
    "GET /parcels/{parcel_id}/access-grants": "access_grants.manage",
    "POST /access-grants/{grant_id}/resend": "access_grants.manage",
    "POST /access-grants/{grant_id}/replace": "access_grants.manage",
    "POST /parcels/{parcel_id}/collect-code/resend": "access_grants.resend_own",
}
"""Who may call each route. A new route is added here, so its rule is a decision someone made."""

NOT_FOR_A_ROLE = {PUBLIC, SIGNED_IN, DEVICE, PROVIDER}
GUARDED = [route for route, rule in ROUTES.items() if rule not in NOT_FOR_A_ROLE]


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
    for route in (route for route, rule in ROUTES.items() if rule != PUBLIC):
        method, path = path_for(route, admin)
        for token in (None, "x" * 43):
            response = service.send(method, path, {} if method != "GET" else None, token=token)
            hidden = 404 if ROUTES[route] == PROVIDER else 401
            assert response.status_code == hidden, route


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
