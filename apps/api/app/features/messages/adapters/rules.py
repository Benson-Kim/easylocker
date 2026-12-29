from datetime import datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from app.features.messages.domain.expected_day import Pace, WorkingDays
from app.features.messages.domain.kinds import Language, Patience
from app.features.messages.domain.quiet_hours import QuietHours
from app.features.messages.ports import Contact, LateRules, MessageRules
from app.features.settings.queries import MESSAGE_SETTINGS, SqlSettingValues

ZONE = ZoneInfo("Africa/Nairobi")


class RulesFromSettings:
    """One query for all of them, however often they are asked for in a transaction."""

    def __init__(self, values: SqlSettingValues) -> None:
        self._values = values
        self._read: tuple[datetime, dict[str, Any]] | None = None

    def _at(self, moment: datetime) -> dict[str, Any]:
        if self._read is None or self._read[0] != moment:
            found = self._values.values(MESSAGE_SETTINGS, moment)
            named = {name.removeprefix("messages."): value for name, value in found.items()}
            self._read = moment, named
        return self._read[1]

    def at(self, moment: datetime) -> MessageRules:
        value = self._at(moment)
        return MessageRules(
            zone=ZONE,
            language=Language.SWAHILI if value["swahili_first"] else Language.ENGLISH,
            quiet=QuietHours(value["quiet_from_hour"], value["quiet_until_hour"], ZONE),
            patience=Patience(
                timedelta(seconds=value["code_report_seconds"]),
                timedelta(minutes=value["report_minutes"]),
            ),
            most_sends=value["most_sends"],
            provider_timeout=timedelta(seconds=value["provider_timeout_seconds"]),
            alarm_after=timedelta(minutes=value["alarm_after_minutes"]),
            take_over_within=timedelta(minutes=value["take_over_minutes"]),
        )

    def late_at(self, moment: datetime) -> LateRules:
        value = self._at(moment)
        return LateRules(
            Pace(
                days=value["expected_after_days"],
                cut_off=value["cut_off_hour"],
                late_from=value["late_from_hour"],
                last_hour=value["last_hour"],
            ),
            WorkingDays(ZONE, frozenset(value["closed_days"].split())),
            value["most_late_notices"],
        )

    def contact(self, moment: datetime) -> Contact:
        value = self._at(moment)
        return Contact(
            value["support_phone"] or None,
            value["support_opens_hour"],
            value["support_closes_hour"],
            ZONE,
        )
