import json
from pathlib import Path

import pytest
from fjell_types import Invalid, Item, Key, loads

from fjell_store_codec import MAX_BYTES, StoreCodec, label

FIX = Path(__file__).resolve().parents[1] / "fixtures"


def read(name):
    return json.loads((FIX / f"{name}.json").read_text(encoding="utf-8"))


vectors = read("wire")
ledger = read("ledger")
rows = loads((FIX / "ledger-items.json").read_text())
codec = StoreCodec(ledger, "lab_A-0")


@pytest.mark.parametrize("v", vectors["vectors"])
def test_wire(v):
    c = StoreCodec(read(v["domain"]), v["scope"])
    item = Item(v["item"])
    p = c.pack(item)
    assert p.space == v["space"] == c.space
    assert p.address == c.address(item.key) == v["space"] + ":" + v["token"]
    assert p.kind == item.key.kt
    assert p.token == v["token"]
    assert p.owner == v["owner"]
    assert p.item == item
    assert p.body == v["body"]
    assert c.unpack(v["body"], item.key) == item
    assert c.unpack(v["body"]) == item


@pytest.mark.parametrize("bad", [*vectors["invalid"], None, 12, b"bad"])
def test_rejects_storage(bad):
    with pytest.raises(Invalid, match="invalid storage record"):
        codec.unpack(bad)


def test_foreign_wrong_and_long():
    packet = codec.pack(rows[2])
    with pytest.raises(Invalid):
        codec.unpack(packet.body, rows[3].key)
    with pytest.raises(Invalid):
        StoreCodec(ledger, "lab_a-0").unpack(packet.body)
    with pytest.raises(Invalid):
        codec.unpack("x" * (MAX_BYTES + 1))
    with pytest.raises(Invalid):
        codec.pack(rows[2].with_fields(category="ø" * (MAX_BYTES // 2)))
    with pytest.raises(ValueError):
        codec.address(rows[1].key.child("entry", "0"))
    with pytest.raises(ValueError):
        codec.pack(rows[2].with_fields(extra="x"))
    with pytest.raises(ValueError):
        codec.address(Key("statement", "s").child("account", "a").child("entry", 0))


@pytest.mark.parametrize("s", ["", "-", "a:b", "a.b", "é", " a", "a\n", "b" * 65, 3, None])
def test_invalid_scopes(s):
    with pytest.raises(Invalid):
        StoreCodec(ledger, s)


def test_pages_and_metrics():
    spec = read("ledger")
    c = StoreCodec(spec, "A")
    spec["items"]["entry"]["fields"]["amountMinor"]["nullable"] = True
    assert len(label("x" * 64)) == 64
    assert c.group("entry", rows[1].key, 1000, 1000000) == rows[1].key.token()
    assert c.group("account", None) == ""
    for kind, owner in [
        ("no", None),
        ("account", rows[0].key),
        ("entry", None),
        ("entry", rows[0].key),
    ]:
        with pytest.raises(Invalid):
            c.group(kind, owner)
    for limit, offset in [(0, 0), (1001, 0), (1, 1_000_001), (4, -1), (True, 0), (2, 1.5)]:
        with pytest.raises(Invalid):
            c.group("account", None, limit, offset)
    c.check_metric("entry", "amountMinor")
    for kind, field in [("entry", "category"), ("entry", "amount"), ("missing", "x")]:
        with pytest.raises(Invalid):
            c.check_metric(kind, field)
    with pytest.raises(Invalid):
        StoreCodec(spec, "A").check_metric("entry", "amountMinor")


@pytest.mark.parametrize("name", ["ledger", "cup"])
def test_snapshot(name):
    c = StoreCodec(read(name), "A")
    all_rows = loads((FIX / f"{name}-items.json").read_text())
    assert c.snapshot(iter(all_rows)) == all_rows
    with pytest.raises(ValueError):
        c.snapshot([*all_rows, all_rows[0]])
    with pytest.raises(ValueError):
        codec.snapshot(rows[:-1])
    with pytest.raises(ValueError):
        codec.snapshot(rows[2:3])
