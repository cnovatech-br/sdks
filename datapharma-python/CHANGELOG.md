# Changelog

All notable changes to `cnovatech-datapharma` are documented here. The format
follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the
project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

First version of the package. It carries the version number shared by every
Cnovatech SDK, so its first release takes the number of the workspace release
it ships in, and it offers the same surface as `cnovatech-datamarket` of that
number, over the Data Pharma API.

### Added

- `DataPharma` and `AsyncDataPharma` clients with configuration from arguments
  or `DATAPHARMA_API_KEY` / `DATAPHARMA_BASE_URL`, connection pooling, context
  manager support and a `repr` that masks the key. `max_retries` and
  `max_units_per_request` are enforced by the shared core. A client can be
  shared between threads; responses, pages and exceptions can be pickled.
- `health()` on both clients: unauthenticated, free of quota cost, and
  tolerant of changes in the unversioned health body.
- Resources covering every read endpoint of the API: `products` (`catalog`,
  `departments`, `brands`, `by_brand`, `get`, `price_history`, `coverage`),
  `stores` (`list`, `find`, `assortment`, `competitors`, `competitiveness`,
  `compare`, `market_position`, `opportunities`), `brands.stores` and
  `account` (`profile`, `usage`, `logs`, `api_keys`). Each method states its
  quota cost and estimates it before sending.
- Trend rankings on `products`: `price_changes()`, `promotions()` and
  `stockouts()`, over a window of 30 or 90 days, filtered by brand, category,
  department, state or free text and ordered by the share of stores involved.
- Per-product detail on `products`: `price_change_detail()`,
  `promotion_detail()` and `stockout_detail()`. One product, store by store,
  as events with a date: each price change with both prices, each promotion
  period, each gap in stock and since when, plus the totals and the breakdown
  by state and by day.
- Per-store lists on `stores`: `promotions()` and `stockouts()`, with the
  situation of the same product in the rest of the market next to each row.
- `products.catalog()` takes `sort_by`, `sort_order` and `min_store_count`,
  and `CatalogProduct` carries `state_store_count`, the stores of the filtered
  state selling the product.
- The account methods, with the models of `cnovatech-datamarket`:
  `profile().usage` has `used`, `limit` and `remaining`, the request log is a
  page with `data`, `meta` and `summary`, `usage()` reports `used` and
  `call_count` by day and by month, and `api_keys()` has `data`.
- Paginated responses with `next_page()`, `iter_pages()` and `iter_all()`
  capped by `max_pages` or `max_units`, plus `estimate_remaining_cost()`.
- `stores.find(name)`: reads up to five pages of results until an exact name
  matches; `StoreNotFoundError` and `AmbiguousStoreError` with the
  candidates otherwise.
- `to_dataframe()` on every list response, with the `pandas` extra.
- `client.usage` (units spent through the client, last balance, refreshed
  by quota errors too) and `client.rate_limit` (per-minute limit from the
  API's headers).
- `cnovatech.datapharma.errors` with `DataPharmaError` as the root of every
  exception the SDK raises, plus `EANNotFoundError`, `StoreNotFoundError`,
  `FilterRequiredError`, `AmbiguousStoreError` and `BudgetExceededError`.
- `cnovatech.datapharma.models`, one module per resource, and
  `cnovatech.datapharma.types` with the input enumerations. `Channel` has one
  value, `"e-commerce"`: every store of the pharmacy base is an online store.
- `__version__`, read from the installed package metadata.
- Guides under `docs/`: quota and costs, pagination, errors and recipes.
- Support for Python 3.10 to 3.15.
