"""Fetch and verify the lidar nodes of lidar_nodes.json (USGS 3DEP, public domain). Standard library and the repo's own
scripts/tls.py (the HTTPS rule: certificate verification by the operating system where it can, never off).

    python -I fetch_ept_nodes.py lidar_nodes.json <dir>

A node already in <dir> with the listed byte count and SHA-256 is kept. Any other is fetched from
<source>/ept-data/<node>.laz, checked, and written only if both match; a mismatch is an error and nothing is written for
that node. One request at a time, a pause between them, three tries. The LAZ never enters the repo.
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from scripts.tls import https_context  # noqa: E402

PAUSE_S = 0.2
TRIES = 3


def ok(p: Path, n: dict) -> bool:
    return p.is_file() and p.stat().st_size == n["bytes"] and hashlib.sha256(p.read_bytes()).hexdigest() == n["sha256"]


def main(argv) -> int:
    doc = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
    out = Path(argv[1])
    out.mkdir(parents=True, exist_ok=True)
    kept = fetched = fetched_bytes = 0
    bad = []
    for n in doc["nodes"]:
        p = out / (n["node"] + ".laz")
        if ok(p, n):
            kept += 1
            continue
        url = f'{doc["source"]}/ept-data/{n["node"]}.laz'
        data = None
        for t in range(TRIES):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "python-urllib"}), timeout=60,
                                            context=https_context()) as r:
                    data = r.read()
                break
            except Exception as e:  # noqa: BLE001  (a retry, then the node is listed as failed)
                print(f"[fetch] {n['node']}: try {t + 1} failed: {e}", flush=True)
                time.sleep(2 + 3 * t)
        if data is None or len(data) != n["bytes"] or hashlib.sha256(data).hexdigest() != n["sha256"]:
            bad.append(n["node"])
            continue
        p.write_bytes(data)
        fetched += 1
        fetched_bytes += len(data)
        time.sleep(PAUSE_S)
    print(f"[fetch] {len(doc['nodes'])} nodes: {kept} already held and verified, {fetched} fetched ({fetched_bytes:,} bytes), "
          f"{len(bad)} failed {bad[:8]}")
    return 1 if bad else 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        raise SystemExit(2)
    raise SystemExit(main(sys.argv[1:]))
