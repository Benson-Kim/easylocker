from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum
from types import MappingProxyType


class SubjectKind(str, Enum):
    LOCATION = "location"
    ORGANISATION = "organisation"
    RIDER = "rider"


class PaperKind(str, Enum):
    BUSINESS_PERMIT = "business_permit"
    HOSTING_AGREEMENT = "hosting_agreement"
    COURIER_LICENCE = "courier_licence"
    CARRIER_AGREEMENT = "carrier_agreement"
    LIABILITY_INSURANCE = "liability_insurance"
    COMPLIANCE_CERTIFICATE = "compliance_certificate"
    RIDING_LICENCE = "riding_licence"
    MOTOR_INSURANCE = "motor_insurance"
    NO_MOTOR = "no_motor"


class VehicleKind(str, Enum):
    MOTORCYCLE = "motorcycle"
    THREE_WHEELER = "three_wheeler"
    LIGHT_VEHICLE = "light_vehicle"


class LicenceClass(str, Enum):
    A1 = "A1"
    A2 = "A2"
    A3 = "A3"
    B1 = "B1"
    B2 = "B2"
    B3 = "B3"
    C1 = "C1"
    C = "C"


class CheckedHow(str, Enum):
    """What the person who checks looked at. A copy alone proves nothing."""

    ISSUERS_LIST = "issuers_list"
    ASKED_ISSUER = "asked_issuer"
    ORIGINAL_SEEN = "original_seen"


@dataclass(frozen=True)
class PaperRule:
    """stops: without it nothing new may begin, whoever agrees. one_holder: its number belongs to
    one subject. named: it is worth nothing in another name than the subject's. at_source: the
    original is not enough, somebody asks whoever issued it."""

    subject: SubjectKind
    stops: bool = False
    one_holder: bool = False
    named: bool = False
    at_source: bool = False


RULES: Mapping[PaperKind, PaperRule] = MappingProxyType(
    {
        PaperKind.BUSINESS_PERMIT: PaperRule(
            SubjectKind.LOCATION, stops=True, one_holder=True, named=True
        ),
        PaperKind.HOSTING_AGREEMENT: PaperRule(SubjectKind.LOCATION),
        PaperKind.COURIER_LICENCE: PaperRule(
            SubjectKind.ORGANISATION, stops=True, one_holder=True, named=True, at_source=True
        ),
        PaperKind.CARRIER_AGREEMENT: PaperRule(SubjectKind.ORGANISATION),
        PaperKind.LIABILITY_INSURANCE: PaperRule(SubjectKind.ORGANISATION),
        PaperKind.COMPLIANCE_CERTIFICATE: PaperRule(SubjectKind.ORGANISATION, named=True),
        PaperKind.RIDING_LICENCE: PaperRule(
            SubjectKind.RIDER, stops=True, one_holder=True, named=True
        ),
        PaperKind.MOTOR_INSURANCE: PaperRule(SubjectKind.RIDER, stops=True),
        PaperKind.NO_MOTOR: PaperRule(SubjectKind.RIDER),
    }
)


def wanted_of(subject: SubjectKind) -> tuple[PaperKind, ...]:
    """Everything that should be on file. NO_MOTOR stands in for the two papers of a motor."""
    return tuple(
        kind
        for kind, rule in RULES.items()
        if rule.subject is subject and kind is not PaperKind.NO_MOTOR
    )
