"""Call every endpoint of one API through its SDK and record the responses.

Two purposes: prove that every model parses what the API really returns, and
refresh the test fixtures with real data, anonymised and with every list cut
to its first five items. The smallest possible requests are used; a run costs
about 31 quota units and prints the exact figure at the end.

Fixtures are named after the ``operationId`` of the matching path in the
OpenAPI document kept next to them, so a new endpoint only needs the document
refreshed.

Usage, from the workspace root, with the product's API key in the environment
or in ``.env`` (``DATAMARKET_API_KEY`` or ``DATAPHARMA_API_KEY``)::

    make capture          # Data Market
    make capture-pharma   # Data Pharma

The client reads ``<PRODUCT>_BASE_URL`` too, so a capture can run against a
local API. ``--skip-account`` leaves the account endpoints out, for a
credential that is not a real account; their fixtures are then left as they are.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

import httpx

from cnovatech.datamarket import DataMarket
from cnovatech.datamarket._config import PRODUCT_SETTINGS as DATA_MARKET_SETTINGS
from cnovatech.datapharma import DataPharma
from cnovatech.datapharma._config import PRODUCT_SETTINGS as DATA_PHARMA_SETTINGS
from cnovatech.sdk_core import errors

if TYPE_CHECKING:
    from collections.abc import Callable

    Client = DataMarket | DataPharma

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
UNKNOWN_EAN = "0000000000000"
# Above the API's maximum window, so the request is refused with a 422 and not billed.
OUT_OF_RANGE_DAYS = 400

ANONYMISED_PROFILE = {
    "id": "a3b1c2d4-e5f6-4a7b-8c9d-0e1f2a3b4c5d",
    "email": "analyst@example.test",
    "name": "Analyst Example",
    "company_name": "Example Retail Ltda",
    "company_document": "12.345.678/0001-90",
    "phone": None,
}

Recorded = tuple[str, str, int, Any]
"""Method, path, status and decoded body of one response."""


@dataclass(frozen=True)
class Product:
    """One API and the SDK package that reads it.

    Attributes:
        package_directory: Workspace member that holds the fixtures.
        build_client: Builds the synchronous client around an httpx client.
        error_overrides: Error codes the SDK types specially.
        sample_search: Catalogue search whose first result is sold widely
            enough to have price changes, promotions and stockouts to record.
    """

    package_directory: str
    build_client: Callable[[httpx.Client], Client]
    error_overrides: frozenset[str]
    sample_search: str

    @property
    def fixtures_directory(self) -> Path:
        """Where the fixtures of the package live."""
        return WORKSPACE_ROOT / self.package_directory / "tests" / "fixtures"

    @property
    def kept_error_codes(self) -> frozenset[str]:
        """Error bodies worth keeping: the specially typed codes and the shape every 422 shares."""
        return self.error_overrides | {"validation_error"}


PRODUCTS = {
    "datamarket": Product(
        package_directory="datamarket-python",
        build_client=lambda http_client: DataMarket(http_client=http_client),
        error_overrides=frozenset(DATA_MARKET_SETTINGS.error_overrides),
        sample_search="coca cola 2l",
    ),
    "datapharma": Product(
        package_directory="datapharma-python",
        build_client=lambda http_client: DataPharma(http_client=http_client),
        error_overrides=frozenset(DATA_PHARMA_SETTINGS.error_overrides),
        sample_search="dorflex uno",
    ),
}


class Recorder:
    """Keeps the raw JSON of every response the client received."""

    def __init__(self) -> None:
        self.responses: list[Recorded] = []

    def __call__(self, response: httpx.Response) -> None:
        """Record one response. Installed as an httpx ``response`` event hook."""
        response.read()
        try:
            payload = response.json()
        except ValueError:
            payload = None
        request = response.request
        self.responses.append((request.method, request.url.path, response.status_code, payload))


def route_names(product: Product) -> list[tuple[str, re.Pattern[str], str]]:
    """``(method, path pattern, operationId)`` for every operation of the OpenAPI document."""
    document = json.loads((product.fixtures_directory / "openapi.json").read_text(encoding="utf-8"))
    routes: list[tuple[str, re.Pattern[str], str]] = []
    for template, item in document["paths"].items():
        literals = re.split(r"\{[^/]+\}", template)
        pattern = re.compile("^" + "[^/]+".join(re.escape(piece) for piece in literals) + "$")
        for method, operation in item.items():
            if isinstance(operation, dict) and "operationId" in operation:
                routes.append((method.upper(), pattern, operation["operationId"]))
    return routes


def fixture_name(
    recorded: Recorded, routes: list[tuple[str, re.Pattern[str], str]], product: Product
) -> str | None:
    """Name of the fixture for a recorded response, or ``None`` when it is not kept.

    Error responses are kept only for the product's :attr:`Product.kept_error_codes`.
    """
    method, path, status_code, payload = recorded
    if status_code >= 400:
        code = payload.get("error") if isinstance(payload, dict) else None
        return f"error_{code}" if code in product.kept_error_codes else None
    for route_method, pattern, name in routes:
        if route_method == method and pattern.match(path):
            return name
    return None


def trim_lists(payload: Any, *, limit: int = 5) -> Any:
    """Keep at most ``limit`` items in every list, so fixtures stay small and readable.

    Counts in summaries and ``meta`` still describe the full response.
    """
    if isinstance(payload, dict):
        return {key: trim_lists(value, limit=limit) for key, value in payload.items()}
    if isinstance(payload, list):
        return [trim_lists(item, limit=limit) for item in payload[:limit]]
    return payload


def anonymise(name: str, payload: Any) -> Any:
    """Strip account identity from the fixtures that carry it.

    The request log and the API keys are a list inside an envelope on one API
    and a differently named or bare list on the other; both are covered.
    """
    if name == "getProfile" and isinstance(payload, dict):
        return {**payload, **ANONYMISED_PROFILE}
    if name == "getUserLogs" and isinstance(payload, dict):
        rows_field = "data" if "data" in payload else "logs"
        entries = [
            {**entry, "ip_address": "203.0.113.10", "api_key_prefix": "dm_12ab"}
            for entry in payload.get(rows_field, [])
        ]
        return {**payload, rows_field: entries}
    if name == "listApiKeys" and isinstance(payload, list):
        return anonymised_keys(payload)
    if name == "listApiKeys" and isinstance(payload, dict):
        return {**payload, "data": anonymised_keys(payload.get("data", []))}
    return payload


def anonymised_keys(keys: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The keys with their identifiers, prefixes and names replaced."""
    return [
        {
            **key,
            "id": f"e1f2a3b4-c5d6-4e7f-8a9b-0c1d2e3f4a5{index}",
            "key_prefix": "dm_12ab",
            "name": f"Key {index + 1}",
        }
        for index, key in enumerate(keys)
    ]


def exercise(client: Client, product: Product, *, skip_account: bool) -> None:
    """Call every endpoint once, with the smallest requests that still return data."""
    client.health()
    if not skip_account:
        client.account.profile()
        client.account.usage()
        client.account.logs(limit=5)
        client.account.api_keys()

    client.products.departments()
    brands = client.products.brands(limit=5)
    catalog = client.products.catalog(search=product.sample_search, limit=5)
    if not catalog.data:
        raise RuntimeError(f"The catalogue returned nothing for {product.sample_search!r}.")
    sample = client.products.get(catalog.data[0].ean)
    client.products.price_history(sample.ean, days=7, store_limit=3)
    client.products.by_brand(sample.brand or brands.data[0].brand, limit=5)
    client.products.coverage([sample.ean, UNKNOWN_EAN])
    client.brands.stores(sample.brand or brands.data[0].brand)

    brand = sample.brand or brands.data[0].brand
    client.products.price_changes(brand=brand, limit=5)
    client.products.promotions(brand=brand, limit=5)
    client.products.stockouts(brand=brand, limit=5)
    client.products.price_change_detail(sample.ean, min_price_change_count=1, limit=5)
    client.products.promotion_detail(sample.ean, limit=5)
    client.products.stockout_detail(sample.ean, limit=5)

    stores = client.stores.list(limit=5)
    store_id = stores.data[0].store_id
    client.stores.assortment(store_id, limit=5)
    competitors = client.stores.competitors(store_id, limit=2)
    client.stores.competitiveness(store_id, limit=2)
    if competitors.data:
        client.stores.compare(store_id, competitors.data[0].store_id, limit=5)
    client.stores.market_position(store_id, limit=5)
    client.stores.opportunities(store_id, limit=5)
    client.stores.stockouts(store_id, limit=5)
    client.stores.promotions(store_id, on_promotion=True, limit=5)

    # These errors are expected and free; their bodies become the error fixtures.
    with contextlib.suppress(errors.NotFoundError):
        client.products.get(UNKNOWN_EAN)
    with contextlib.suppress(errors.BadRequestError):
        client.products.catalog(page=21)
    with contextlib.suppress(errors.UnprocessableEntityError):
        client.products.price_history(sample.ean, days=OUT_OF_RANGE_DAYS)


def write_fixtures(responses: list[Recorded], product: Product) -> list[str]:
    """Write one fixture per recorded response that has a name. Returns the names written."""
    routes = route_names(product)
    written: list[str] = []
    for recorded in responses:
        name = fixture_name(recorded, routes, product)
        payload = recorded[3]
        if name is None or payload is None:
            continue
        content = trim_lists(anonymise(name, payload))
        (product.fixtures_directory / f"{name}.json").write_text(
            json.dumps(content, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        written.append(name)
    return written


def parse_arguments(argv: list[str]) -> argparse.Namespace:
    """Which product to capture, and whether the account endpoints are part of it."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument(
        "product",
        nargs="?",
        default="datamarket",
        choices=sorted(PRODUCTS),
        help="API to capture (default: datamarket)",
    )
    parser.add_argument(
        "--skip-account",
        action="store_true",
        help="leave out the account endpoints, which need a real account",
    )
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    """Run the capture and write the fixtures. Returns the process exit status.

    Whatever was recorded before a failure is still written, so the quota
    already spent is not wasted on a second run.
    """
    arguments = parse_arguments(argv)
    product = PRODUCTS[arguments.product]
    recorder = Recorder()
    http_client = httpx.Client(event_hooks={"response": [recorder]})
    spent = 0
    status = 0
    try:
        with product.build_client(http_client) as client:
            try:
                exercise(client, product, skip_account=arguments.skip_account)
            finally:
                spent = client.usage.spent
    except errors.ConfigurationError as exc:
        print(f"Cannot run: {exc}", file=sys.stderr)
        return 2
    except (errors.CnovatechError, RuntimeError) as exc:
        print(f"Stopped early: {exc}", file=sys.stderr)
        status = 1
    finally:
        http_client.close()

    written = write_fixtures(recorder.responses, product)
    print(f"{len(written)} fixtures written to {product.fixtures_directory}")
    for name in sorted(written):
        print(f"  {name}.json")
    print(f"Quota spent in this run: {spent} units")
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
