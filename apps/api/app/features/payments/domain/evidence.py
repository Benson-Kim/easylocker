from dataclasses import dataclass, field, replace

from app.features.payments.domain.money import Money


@dataclass(frozen=True)
class Evidence:
    """What was said about the money. Reported came in a callback, confirmed answers our query."""

    reported_amount: Money | None = None
    confirmed_amount: Money | None = None
    reported_receipt: str | None = field(default=None, repr=False)
    confirmed_receipt: str | None = field(default=None, repr=False)

    @property
    def receipt(self) -> str | None:
        return self.confirmed_receipt or self.reported_receipt

    def with_report(self, expected: Money, amount: Money | None, receipt: str | None) -> "Evidence":
        """A reported amount that differs from ours is never replaced by a later report."""
        keep_amount = amount is None or self.reported_amount not in (None, expected)
        return replace(
            self,
            reported_amount=self.reported_amount if keep_amount else amount,
            reported_receipt=self.reported_receipt or receipt,
        )

    def with_answer(self, amount: Money | None, receipt: str | None) -> "Evidence":
        return replace(
            self,
            confirmed_amount=amount or self.confirmed_amount,
            confirmed_receipt=self.confirmed_receipt or receipt,
        )

    def contradicts(self, expected: Money) -> bool:
        """The provider's own answer about the amount outweighs any report."""
        known = self.confirmed_amount or self.reported_amount
        return known is not None and known != expected

    def is_only_a_contradiction(self, expected: Money) -> bool:
        """A report disagrees and the provider has not yet stated the amount to us."""
        return self.confirmed_amount is None and self.contradicts(expected)

    @property
    def claims_payment(self) -> bool:
        return self.reported_amount is not None or self.reported_receipt is not None

    def has_other_receipt(self, receipt: str | None) -> bool:
        return None not in (receipt, self.receipt) and receipt != self.receipt
