"""Bangladesh (+880) and international E.164 phone normalization via phonenumbers."""

import phonenumbers


def normalize_phone_e164(raw_phone: str, default_region: str = "BD") -> str:
    """Parse and format a phone number strictly as E.164 (e.g., +8801712345678)."""
    if not raw_phone or not raw_phone.strip():
        raise ValueError("Phone number is required")
    try:
        parsed = phonenumbers.parse(raw_phone.strip(), default_region)
    except phonenumbers.NumberParseException as exc:
        raise ValueError(f"Invalid phone number: {raw_phone}") from exc
    if not phonenumbers.is_possible_number(parsed) or not phonenumbers.is_valid_number(parsed):
        raise ValueError(f"Invalid phone number: {raw_phone}")
    return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
