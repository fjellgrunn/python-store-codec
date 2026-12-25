"""Storage format 1. Validate a full record before storage or after rehydration."""

from __future__ import annotations

import json
import re
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

import fjell_schema as schema
from fjell_types import Invalid, Item, Key, check

MAX_BYTES = 1_048_576
_LABEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")


def label(value: str) -> str:
    """An opaque, case-sensitive scope label chosen by the application."""
    check(isinstance(value, str) and _LABEL.fullmatch(value) is not None, "invalid label")
    return value


@dataclass(frozen=True, slots=True)
class Packet:
    address: str
    space: str
    token: str
    kind: str
    owner: str
    body: str
    item: Item


class StoreCodec:
    """A domain and authorized scope. A label alone does not grant access."""

    def __init__(self, profile: dict[str, Any], scope: str) -> None:
        self._model = schema.domain(profile)
        self._space = f"fjell:s1:{self._model['name']}:{self._model['version']}:{label(scope)}"

    @property
    def space(self) -> str:
        return self._space

    def address(self, request: Key) -> str:
        schema.key(self._model, request.to_dict())
        return self.space + ":" + request.token()

    def group(self, kind: str, owner: Key | None, limit: int = 50, offset: int = 0) -> str:
        """Validate the page and its parent before a collection query."""
        check(type(limit) is int and 1 <= limit <= 1000, "invalid limit")
        check(type(offset) is int and 0 <= offset <= 1_000_000, "invalid offset")
        check(isinstance(kind, str) and kind in self._model["items"], "unknown kind")
        parents = self._model["items"][kind]["parents"]
        if owner is None:
            check(not parents, "parent required")
            return ""
        schema.key(self._model, owner.to_dict())
        check(bool(parents) and parents[0] == owner.kt, "unexpected parent")
        return owner.token()

    def check_metric(self, kind: str, field: str) -> None:
        """Only a non-null integer can contribute to an exact sum."""
        check(isinstance(kind, str) and isinstance(field, str), "invalid field")
        metric = self._model["items"].get(kind, {}).get("fields", {}).get(field, {})
        check(metric.get("type") == "integer" and not metric.get("nullable"), "invalid metric")

    def snapshot(self, rows: Iterable[Item]) -> list[Item]:
        """Validate the complete, closed set including references."""
        checked = schema.snapshot(self._model, [row.to_dict() for row in rows])
        return [Item(row) for row in checked]

    def pack(self, value: Item) -> Packet:
        raw = schema.item(self._model, value.to_dict())
        current = Item(raw)
        key = current.key
        owner = key.parent()
        body = json.dumps(
            {"item": raw, "space": self.space},
            ensure_ascii=False,
            sort_keys=True,
            allow_nan=False,
            separators=(",", ":"),
        )
        check(len(body.encode("utf-8")) <= MAX_BYTES, "oversized record")
        return Packet(
            self.address(key),
            self.space,
            key.token(),
            key.kt,
            owner.token() if owner else "",
            body,
            current,
        )

    def unpack(self, body: str, expected: Key | None = None) -> Item:
        """Only accept bytes in the shared format, including the exact scope."""
        try:
            check(
                isinstance(body, str)
                and len(body) <= MAX_BYTES
                and len(body.encode("utf-8")) <= MAX_BYTES,
                "oversized record",
            )
            raw = json.loads(body)
            check(isinstance(raw, dict) and "item" in raw, "record required")
            packet = self.pack(Item(raw["item"]))
            # This comparison also rejects duplicate members, non-canonical
            # numeric forms, foreign scopes and any stray envelope keys.
            check(packet.body == body, "wrong format")
            if expected is not None:
                check(packet.address == self.address(expected), "wrong address")
            return packet.item
        except (ValueError, TypeError, RecursionError, OverflowError):
            raise Invalid("invalid storage record") from None
