"""Input enumerations of the Data Pharma API, as ``Literal`` types.

They give editors completion and let type checkers catch a wrong value before
the request is sent. Output fields with the same vocabulary are plain strings,
so a value the API adds later never breaks parsing.
"""

from __future__ import annotations

from typing import Literal

Channel = Literal["e-commerce"]
"""Sales channel of a store. Every store of the pharmacy base is an online store."""

MarketScope = Literal["all", "same_state", "neighbors"]
"""Which stores make up the market: the whole country, the store's state, or that state and its neighbours."""

Granularity = Literal["daily", "weekly", "monthly"]
"""Period of a price history series."""

OpportunityType = Literal["increase", "decrease", "comfortable"]
"""Repricing opportunity: price can go up, is above the market, or sits within the band."""

PricePosition = Literal["all", "below", "aligned", "above", "unavailable"]
"""Filter of a comparison by price position against the competitor."""

OfferSortBy = Literal["price", "store_name", "available"]
"""Ordering of the offers of a product."""

ComparisonSortBy = Literal["price_diff_pct", "product_name", "category"]
"""Ordering of a product-by-product comparison."""

SortOrder = Literal["asc", "desc"]
"""Ascending or descending."""

LogStatus = Literal["success", "error"]
"""Outcome filter of the request log: 2xx responses, or 4xx and above."""

CatalogSortBy = Literal[
    "store_count",
    "state_store_count",
    "median_price",
    "min_price",
    "max_price",
    "price_range_pct",
    "availability_pct",
    "product_name",
]
"""Ordering of the catalogue. ``state_store_count`` needs the ``state`` filter."""

TrendWindow = Literal[30, 90]
"""Window of the trend endpoints, in days."""

PriceChangeSortBy = Literal[
    "repriced_store_pct",
    "repriced_store_count",
    "price_change_count",
    "price_variation_pct",
    "store_count",
]
"""Ordering of the price change ranking."""

PromotionSortBy = Literal[
    "promo_store_pct",
    "promo_store_count",
    "median_discount_pct",
    "max_discount_pct",
    "store_count",
]
"""Ordering of the promotion ranking."""

StockoutSortBy = Literal["stockout_store_pct", "stockout_store_count", "store_count"]
"""Ordering of the stockout ranking."""

StoreStockoutSortBy = Literal["store_count", "stockout_store_pct", "product_name"]
"""Ordering of the stockouts of a store: by the market that sells the product, or by name."""

StorePromotionSortBy = Literal[
    "discount_pct", "median_discount_pct", "promo_store_pct", "store_count", "product_name"
]
"""Ordering of the promotions of a store."""
