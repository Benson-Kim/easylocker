from datetime import date

from app.features.locations.domain.location import Location
from app.features.locations.domain.values import zone_named
from app.features.locations.ports import ActivationRequirements, Schedules, TermsOfLocations
from app.shared.request_context import RequestContext


def local_date(context: RequestContext, location: Location) -> date:
    return context.now().astimezone(zone_named(location.details.timezone)).date()


class Readiness:
    def __init__(
        self,
        context: RequestContext,
        schedules: Schedules,
        terms: TermsOfLocations,
        requirements: ActivationRequirements,
    ) -> None:
        self._context = context
        self._schedules = schedules
        self._terms = terms
        self._requirements = requirements

    def missing(self, location: Location) -> frozenset[str]:
        return self.missing_records(location) | self.missing_basics(location)

    def missing_records(self, location: Location) -> frozenset[str]:
        return self._requirements.unmet(location, self._context.now())

    def missing_basics(self, location: Location) -> frozenset[str]:
        """What a location cannot work without, whoever agrees."""
        missing = set()
        if not self._schedules.of(location).ever_opens:
            missing.add("opening hours")
        terms = self._terms.of(location.id)
        today = local_date(self._context, location)
        if location.needs_terms and (terms is None or not terms.in_force(today)):
            missing.add("point terms")
        return frozenset(missing)
