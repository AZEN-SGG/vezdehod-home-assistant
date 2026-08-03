"""Privacy invariants for integration account metadata."""

from custom_components.vezdehod.const import account_title


def test_account_title_is_stable_and_contains_no_phone_number() -> None:
    phone = "79991234567"
    title = account_title("0123456789abcdef")

    assert title == account_title("0123456789abcdef")
    assert title != account_title("fedcba9876543210")
    assert phone not in title
    assert "+7" not in title
    assert title.startswith("Вездеход ")
