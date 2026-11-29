"""Lookup of a store by name across result pages."""

from __future__ import annotations

import pickle
from typing import TYPE_CHECKING

import pytest
from conftest import STORES_PATH, stores_page

from cnovatech.datapharma import errors
from cnovatech.datapharma.resources.stores import FIND_MAX_PAGES

if TYPE_CHECKING:
    from conftest import FakeAPI


def test_exact_match_on_a_later_page_is_found(api: FakeAPI) -> None:
    api.respond(
        "GET",
        STORES_PATH,
        stores_page("Drogaria Azul", "Drogaria Verde", pages=2),
        params={"page": "1"},
    )
    api.respond(
        "GET",
        STORES_PATH,
        stores_page("Drogaria", "Drogaria Rosa", page=2, pages=2),
        params={"page": "2"},
    )

    with api.client() as client:
        found = client.stores.find("drogaria")

    assert found.store_name == "Drogaria"
    assert [dict(request.url.params)["page"] for request in api.requests] == ["1", "2"]
    assert client.usage.spent == 2


def test_search_stops_at_the_page_with_the_exact_match(api: FakeAPI) -> None:
    api.respond("GET", STORES_PATH, stores_page("Drogaria", "Drogaria Verde", pages=3))

    with api.client() as client:
        found = client.stores.find("Drogaria")

    assert found.store_name == "Drogaria"
    assert len(api.requests) == 1


def test_candidates_from_every_page_are_reported_when_none_is_exact(api: FakeAPI) -> None:
    api.respond(
        "GET",
        STORES_PATH,
        stores_page("Drogaria Azul", "Drogaria Verde", pages=2),
        params={"page": "1"},
    )
    api.respond(
        "GET", STORES_PATH, stores_page("Drogaria Rosa", page=2, pages=2), params={"page": "2"}
    )

    with api.client() as client, pytest.raises(errors.AmbiguousStoreError) as excinfo:
        client.stores.find("Drogaria")

    assert [store.store_name for store in excinfo.value.candidates] == [
        "Drogaria Azul",
        "Drogaria Verde",
        "Drogaria Rosa",
    ]
    assert client.usage.spent == 2


@pytest.mark.parametrize("name", ["", "   ", "\t"])
def test_blank_name_is_refused_before_sending(api: FakeAPI, name: str) -> None:
    """A blank search would match every store and walk five pages for nothing."""
    with api.client() as client, pytest.raises(errors.InvalidRequestError, match="name"):
        client.stores.find(name)

    assert api.requests == []


def test_ambiguity_names_five_candidates_and_counts_the_rest(api: FakeAPI) -> None:
    names = [f"Drogaria {index}" for index in range(1, 8)]
    api.respond("GET", STORES_PATH, stores_page(*names))

    with api.client() as client, pytest.raises(errors.AmbiguousStoreError) as excinfo:
        client.stores.find("Drogaria")

    error = excinfo.value
    assert "'Drogaria 5' and 2 more" in str(error)
    assert "'Drogaria 6'" not in str(error)
    assert [store.store_name for store in error.candidates] == names

    restored = pickle.loads(pickle.dumps(error))  # noqa: S301 - our own bytes
    assert str(restored) == str(error)
    assert restored.name == "Drogaria"
    assert restored.candidates == error.candidates


def test_search_is_bounded(api: FakeAPI) -> None:
    for page in range(1, 11):
        api.respond(
            "GET",
            STORES_PATH,
            stores_page(f"Drogaria {page}", page=page, pages=10),
            params={"page": str(page)},
        )

    with api.client() as client, pytest.raises(errors.AmbiguousStoreError):
        client.stores.find("Drogaria")

    assert len(api.requests) == FIND_MAX_PAGES
    assert client.usage.spent == FIND_MAX_PAGES


async def test_async_find_walks_pages_too(api: FakeAPI) -> None:
    api.respond("GET", STORES_PATH, stores_page("Drogaria Azul", pages=2), params={"page": "1"})
    api.respond("GET", STORES_PATH, stores_page("Drogaria", page=2, pages=2), params={"page": "2"})

    async with api.async_client() as client:
        found = await client.stores.find("Drogaria", state="sp")

    assert found.store_name == "Drogaria"
    assert client.usage.spent == 2
