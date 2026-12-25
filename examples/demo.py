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
