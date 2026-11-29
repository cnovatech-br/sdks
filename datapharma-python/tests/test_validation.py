"""Validation rules specific to the Data Pharma API."""

from __future__ import annotations

import pytest

from cnovatech.datapharma import errors
from cnovatech.datapharma.resources._validation import validate_ean, validate_state


@pytest.mark.parametrize(
    "code", ["78910580", "12345678901", "789105800115", "7891058001155", " 12345678901234 "]
)
def test_valid_eans(code: str) -> None:
    assert validate_ean(code) == code.strip()


@pytest.mark.parametrize(
    "code", ["", "1234567", "123456789", "1234567890", "123456789012345", "78910580O1155"]
)
def test_invalid_eans(code: str) -> None:
    with pytest.raises(errors.InvalidRequestError, match="ean must contain only digits"):
        validate_ean(code)


def test_state_is_upper_cased_and_none_passes() -> None:
    assert validate_state("sp") == "SP"
    assert validate_state(" rj ") == "RJ"
    assert validate_state(None) is None


@pytest.mark.parametrize("value", ["", "S", "SPP", "S1", "ÇA"])
def test_invalid_states(value: str) -> None:
    with pytest.raises(errors.InvalidRequestError, match="two-letter state code"):
        validate_state(value)
