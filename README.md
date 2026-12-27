# fjell-store-codec · Python

Encode complete Items and check the supplied scope, schema version and typed key before returning decoded data.

[Source release 0.1.0](https://github.com/fjellgrunn/python-store-codec/tree/8a1b1aef788d1c1feeb5e18a62d392ee719eb62b) · [Tests](tests) · [Integration checks](docs/playbooks.md)

## Encode and verify an Item

Encode entry `0` under account `A`. Decode it in the same scope and confirm the ID type, parent order and value survive. Repeat under account `B` and require a different address. Refuse an encoded body whose key differs from the requested key.

**Public API** · `StoreCodec`, `Packet`, `label`

## Install in an application

Use Python 3.11 or later with Git. Run this in a virtual environment.

```sh
python -m pip install 'fjell-store-codec @ git+https://github.com/fjellgrunn/python-store-codec@8a1b1aef788d1c1feeb5e18a62d392ee719eb62b'
```

[API reference](https://getfjell.com/store-codec.html?language=python) · [Diagram](https://getfjell.com/diagrams.html?language=python#flow-store-codec) · [Dependencies](https://getfjell.com/architecture.html?language=python#part-store-codec)

## Run the example

This is a v0.1.0 source project. Start in a clean checkout with Python 3.11+ in a virtual environment.
The included account and season fixtures run locally. No service or database is required.

```sh
python -m pip install . && python examples/demo.py
```

The example returns five rows and reads −1250 minor units from entry zero in statement 2026-11, account acct-7.

```python
import json
from pathlib import Path

from fjell_types import loads

from fjell_store_codec import StoreCodec

fixtures = Path(__file__).resolve().parents[1] / "fixtures"
codec = StoreCodec(json.loads((fixtures / "ledger.json").read_text()), "demo")
rows = codec.snapshot(loads((fixtures / "ledger-items.json").read_text()))
packet = codec.pack(rows[2])
entry = codec.unpack(packet.body, rows[2].key)
print(
    json.dumps(
        {
            "space": codec.space,
            "rows": len(rows),
            "token": packet.token,
            "amountMinor": entry.to_dict()["amountMinor"],
        }
    )
)
```

## When to use it

Choose this codec when two storage engines or runtimes must agree on a physical address or compare a complete value byte for byte. Use `pack` for one Item. Use `snapshot` before a whole import to catch duplicate identities, missing parents and dangling references.

For an ordinary local table, a primary key and a database constraint may suffice. For projections, use Fjell Schema. For arbitrary JSON, hydrated graphs, fractional numbers or transparent migration of legacy layouts, choose a different format.

## Format 1

| Property | Contract |
| --- | --- |
| Space | `fjell:s1:<domain>:<version>:<scope>`, case-sensitive. The application assigns a scope of 1–64 ASCII letters, digits, `_` or `-` starting with a letter or digit. |
| Token | Compact JSON array of kind, typed ID and each `[kind, location ID]` pair from nearest parent to root. |
| Address | Space, a colon, then the entire token. Treat as opaque. Never split on colons inside IDs. |
| Owner | Token of the immediate parent with all its own locations, or an empty string for a primary Item. |
| Body | UTF-8 JSON with exactly `item` and `space`. Keys sorted by ASCII, no whitespace, shortest decimal safe integers, no unnecessary escapes, at most 1,048,576 bytes. |
| Read | Give `unpack` the body and the requested key. The codec validates the Item and requires the canonical bytes and address to agree. |

For example, `["entry",0,["statement","2026-11"],["account","acct-7"]]`
identifies one entry. The merchant reference can change without moving the entry.
An account ID of `"0"` remains a string. Optional deletion times and references
are preserved. See [the shared wire vectors](fixtures/wire.json) for exact bytes.

Use a distinct domain name or increment the domain version when the contract
changes. Two unrelated profiles with the same name, version and scope would
share storage. The envelope is neither encrypted nor authenticated. Validate
permissions before constructing a codec. Apply size limits before parsing a
transport, and use a backend with appropriate access controls. The codec
checks a single record's shape without fetching its parents or references.

`group` checks a page of 1–1000 direct children at offset 0–1,000,000.
The metric check accepts only required integer fields. The application still
decides whether summing a field makes sense and enforces common units.

## Verify a change

```sh
python -m pip install -e '.[dev]'
python -m pip check && ruff check src tests && ruff format --check src tests
mypy src && python -m pytest && python examples/demo.py && python -m build
```

Use the pinned revisions in this repository. See the [playbooks](docs/playbooks.md)
for failure cases and the [Apache 2.0 license](LICENSE) for terms.
