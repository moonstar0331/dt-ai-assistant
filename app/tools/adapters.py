"""Adapters a declaration may name: the functions that turn an API reply into the figures of an answer."""

from app.tools import asset, bvd

ADAPTERS = {**asset.ADAPTERS, **bvd.ADAPTERS}
