# Fixtures

One JSON response per endpoint, one per error code the SDK handles specially
and one for the validation error every 422 shares, named after the endpoint's
`operationId` or the error code: `healthCheck.json`, `getCatalog.json`,
`getProductByEan.json`, `error_ean_not_found.json`, `error_validation_error.json`,
and so on.

They are captured from the API through the SDK itself, anonymised (account
identity, IP addresses and key prefixes are replaced) and trimmed: every list
keeps its first five items, while counts in `summary` and `meta` still
describe the full response. `test_models.py` checks that each one parses into
its model and serialises back unchanged. The market data they contain is a
sample of what the API serves to every customer, published here with
Cnovatech's authorisation for testing and documentation only; it is not
licensed for any other use.

## Where the current set came from

The set in this directory predates the first release of the package and was
not recorded from production:

- The 24 data responses and the three error bodies were captured on
  2026-11-29 from the API running locally over the production database, with
  a credential that is not metered. That is why `usage` carries a
  `query_cost` and `null` in `used`, `limit` and `remaining`.
- `getProfile.json`, `getUsage.json`, `getUserLogs.json` and
  `listApiKeys.json` were written by hand from the response the account
  routes build, since those routes need a real account.
- `openapi.json` came from the same local API.

Capture the whole set again from production once the trend routes are live
there, with `DATAPHARMA_API_KEY` set or present in `.env`, and replace this
section with one line saying so:

```bash
make capture-pharma   # about 31 quota units
curl -s https://data.pharma.cnovatech.com.br/openapi.json > tests/fixtures/openapi.json
```

`openapi.json` is the OpenAPI document of the API. `test_contract.py` uses it
to verify that every live, read-only operation has a counterpart in the SDK.

To capture from an API running locally, point the client at it and leave the
account endpoints out when the credential is not a real account:

```bash
DATAPHARMA_BASE_URL=http://127.0.0.1:8012 DATAPHARMA_API_KEY=... \
  uv run python scripts/capture_fixtures.py datapharma --skip-account
```
