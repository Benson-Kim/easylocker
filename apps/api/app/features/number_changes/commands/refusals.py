from app.shared.errors import Conflict, Forbidden, NotFound


def change_not_found() -> NotFound:
    return NotFound("There is no such change.")


def parcel_not_found() -> NotFound:
    return NotFound("Parcel not found.")


def still_with_the_seller() -> Conflict:
    return Conflict(
        "The seller still has this parcel and can correct the number alone.",
        code="seller_can_correct",
    )


def too_late() -> Conflict:
    return Conflict("The number of this parcel cannot be changed now.", code="number_cannot_change")


def somebody_has_a_part() -> Conflict:
    return Conflict(
        "This number belongs to somebody who has a part in the way of this parcel.",
        code="number_of_somebody_involved",
    )


def own_parcel() -> Forbidden:
    return Forbidden("Someone else has to decide about this.", code="own_parcel")
