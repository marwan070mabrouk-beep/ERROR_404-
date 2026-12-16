"""Measure LDPC bit error rates once; the UEP allocator uses this table."""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1"); os.environ.setdefault("OMP_NUM_THREADS", "1")
import json
from multiprocessing import Pool
import numpy as np
from codes import LDPC, UEP_LDPC
from uep import P_GRID, ROOT

BITS = 512 * 4096        # about 2.1 million information bits per point


def job(a):
    (n, k), p = a
    code, errors = LDPC(n, k), 0
    rng = np.random.default_rng([777, n, int(p * 1e6)])
    for _ in range(8):
        b = rng.integers(0, 2, BITS // 8, dtype=np.uint8)
        x = code.encode(b)
        errors += int((code.decode(x ^ (rng.random(x.size) < p), p) != b).sum())
    # With zero observed errors use 1/BITS, so the allocator never assumes BER = 0.
    return f"{p:g}", code.name, max(errors, 1) / BITS


if __name__ == "__main__":
    [LDPC(*c) for c in UEP_LDPC]
    table = {}
    with Pool(8) as pool:
        for p, name, ber in pool.imap(job, [(c, p) for p in P_GRID for c in UEP_LDPC]):
            table.setdefault(p, {})[name] = ber
    (ROOT / "results" / "ldpc_calibration.json").write_text(json.dumps(table, indent=1))
