from app.shared.errors import ValidationFailed
from easylocker_rules.phone import PHONE_COUNTRIES, normalise_phone

HOME_COUNTRY = "KE"
COUNTRIES = tuple(PHONE_COUNTRIES)
MAX_EMAIL_LENGTH = 254


def phone_number(text: str, country: str = HOME_COUNTRY) -> str:
    if country not in PHONE_COUNTRIES:
        raise ValidationFailed("We do not work in this country yet.", code="unknown_country")
    number = normalise_phone(text, country)
    if number is None:
        raise ValidationFailed("This is not a mobile number we can use.", code="invalid_phone")
    return number


def email_address(text: str) -> str:
    """Checks the shape only. Whether it can receive mail is known once a message arrives."""
    email = text.strip().lower()
    name, _, domain = email.rpartition("@")
    plain = email.isascii() and email.isprintable() and " " not in email
    if not (plain and name and "@" not in name and "." in domain.strip(".")):
        raise ValidationFailed("This is not an email address we can use.", code="invalid_email")
    if len(email) > MAX_EMAIL_LENGTH:
        raise ValidationFailed("This email address is too long.", code="invalid_email")
    return email
