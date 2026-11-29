"""Official Python SDK for the Cnovatech Data Pharma API.

Typical use::

    from cnovatech.datapharma import DataPharma

    with DataPharma() as client:  # reads DATAPHARMA_API_KEY
        product = client.products.get("7891058001155", state="SP")
        print(product.market.median_price, product.usage.remaining)

``AsyncDataPharma`` offers the same surface with coroutines.
"""

from __future__ import annotations

from . import errors, models, types
from ._client import AsyncDataPharma, DataPharma
from ._version import __version__

__all__ = ["AsyncDataPharma", "DataPharma", "__version__", "errors", "models", "types"]
