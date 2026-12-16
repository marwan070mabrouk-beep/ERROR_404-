"""Channel codes: uncoded, repetition, Hamming (7,4) and sparse LDPC codes.

Every code has the same interface:
    code.encode(bits)         -> transmitted bits
    code.decode(received, p)  -> recovered bits
    code.expansion            -> transmitted bits per information bit (1/rate)
"""
from fractions import Fraction
from itertools import product
from pathlib import Path
import numpy as np

CACHE = Path(__file__).resolve().parent / "ldpc_matrices.npz"


class Uncoded:
    name, expansion = "Uncoded", Fraction(1)

    def encode(self, bits):
        return bits.copy()

    def decode(self, r, p):
        return r.copy()

    def ber(self, p):
        return p


class Drop:
    """The plane is not transmitted. The receiver fills in a mid value."""
    name, expansion = "Drop", Fraction(0)

    def encode(self, bits):
        return bits[:0]

    def decode(self, r, p):
        raise RuntimeError("Dropped planes are filled by the image receiver")

    def ber(self, p):
        return 0.5


class Repetition:
    def __init__(self, n):
        self.n, self.name, self.expansion = n, f"Rep-{n}", Fraction(n)

    def encode(self, bits):
        return np.repeat(bits, self.n)

    def decode(self, r, p):
        return (r.reshape(-1, self.n).sum(1) > self.n // 2).astype(np.uint8)

    def ber(self, p):
        from math import comb
        return sum(comb(self.n, e) * p**e * (1 - p)**(self.n - e)
                   for e in range(self.n // 2 + 1, self.n + 1))


class Hamming74:
    name, expansion = "Hamming", Fraction(7, 4)
    P = np.array([[1, 1, 0], [1, 0, 1], [0, 1, 1], [1, 1, 1]], np.uint8)
    G = np.hstack([np.eye(4, dtype=np.uint8), P])
    H = np.hstack([P.T, np.eye(3, dtype=np.uint8)])

    def __init__(self):
        # Syndrome (as a number 0..7) -> error pattern to XOR.
        self.fix = np.zeros((8, 7), np.uint8)
        for j in range(7):
            self.fix[self.H[:, j] @ (4, 2, 1), j] = 1

    def encode(self, bits):
        return ((bits.reshape(-1, 4) @ self.G) & 1).reshape(-1)

    def decode(self, r, p=None):
        r = r.reshape(-1, 7)
        s = ((r @ self.H.T) & 1) @ np.array([4, 2, 1])
        return (r ^ self.fix[s])[:, :4].reshape(-1)

    def ber(self, p):
        """Exact information-bit error rate: sum over all 128 error patterns."""
        e = np.array(list(product((0, 1), repeat=7)), np.uint8)
        w = e.sum(1)
        wrong = self.decode(e.reshape(-1)).reshape(-1, 4).mean(1)
        return float((p**w * (1 - p)**(7 - w) * wrong).sum())


# ---------------------------------------------------------------- LDPC

def sparse_matrix(n, m, seed):
    """Random H: 3 ones per column, near-equal row weights, no 4-cycles, full rank."""
    for attempt in range(2000):
        rng = np.random.default_rng([seed, n, m, attempt])
        H = np.zeros((m, n), np.uint8)
        deg = np.zeros(m, int)
        share = np.eye(m, dtype=bool)      # pairs of checks already sharing a column
        cap = -(-3 * n // m)
        ok = True
        for j in range(n):
            chosen, blocked = [], deg >= cap
            for _ in range(3):
                free = np.flatnonzero(~blocked)
                if not len(free):
                    ok = False
                    break
                low = free[deg[free] == deg[free].min()]
                c = int(rng.choice(low))
                chosen.append(c)
                blocked = blocked | share[c]
            if not ok:
                break
            for a in chosen:
                H[a, j] = 1
                deg[a] += 1
                share[a, chosen] = True
        if ok:
            try:
                return systematic(H)
            except ValueError:
                pass
    raise RuntimeError(f"No matrix found for n={n}, m={m}")


def systematic(H):
    """Reorder columns so that codeword = [information | parity]; return H, parity map."""
    R, (m, n) = H.copy(), H.shape
    pivots, row = [], 0
    for col in range(n - 1, -1, -1):
        hit = np.flatnonzero(R[row:, col])
        if not len(hit):
            continue
        R[[row, row + hit[0]]] = R[[row + hit[0], row]]
        others = np.flatnonzero(R[:, col])
        others = others[others != row]
        R[others] ^= R[row]
        pivots.append(col)
        row += 1
        if row == m:
            break
    if row < m:
        raise ValueError("H is not full rank")
    info = np.setdiff1d(np.arange(n), pivots)
    order = np.concatenate([info, pivots])
    return H[:, order], R[:, info].T      # parity = message @ second matrix


# The (28,16) matrix of the previous experiment, kept unchanged.
SHORT = ((0, 3, 4), (0, 10, 11), (2, 7, 11), (4, 6, 7), (3, 8, 9), (1, 4, 5),
         (2, 3, 10), (0, 5, 6), (1, 7, 9), (5, 8, 11), (0, 1, 2), (6, 9, 11),
         (2, 4, 8), (7, 8, 10), (5, 9, 10), (1, 3, 6))


def short_matrix():
    A = np.zeros((12, 16), np.uint8)
    for j, checks in enumerate(SHORT):
        A[list(checks), j] = 1
    return np.hstack([A, np.eye(12, dtype=np.uint8)]), A.T


class LDPC:
    """Sparse parity-check code decoded by sum-product belief propagation."""

    def __init__(self, n, k, max_iter=50):
        self.n, self.k, self.max_iter = n, k, max_iter
        self.name, self.expansion = f"LDPC({n},{k})", Fraction(n, k)
        self.H, self.A = load_matrix(n, k)
        checks, variables = np.nonzero(self.H)
        E = len(checks)
        self.edge_var = variables
        # Edge lists padded with the dummy edge E (so degrees may differ).
        self.by_check = self._pad(checks, n - k, E)
        self.by_var = self._pad(variables, n, E)
        self.slot = np.empty(E, int)       # where each edge sits in by_check
        c, s = np.nonzero(self.by_check < E)
        self.slot[self.by_check[c, s]] = c * self.by_check.shape[1] + s
        self.last_iterations = 0.0

    @staticmethod
    def _pad(owner, count, E):
        out = np.full((count, np.bincount(owner).max()), E)
        fill = np.zeros(count, int)
        for e, o in enumerate(owner):
            out[o, fill[o]] = e
            fill[o] += 1
        return out

    def encode(self, bits):
        m = bits.reshape(-1, self.k)
        parity = (m.astype(np.float32) @ self.A.astype(np.float32)).astype(np.int64) & 1
        return np.hstack([m, parity.astype(np.uint8)]).reshape(-1)

    def decode(self, r, p, chunk=32):
        """Decode in small groups of blocks (same result, faster in memory)."""
        r = r.reshape(-1, self.n)
        step = max(1, chunk * 1024 // self.n)
        parts = [self._decode(r[i:i + step], p) for i in range(0, len(r), step)]
        self.last_iterations = sum(t for _, t in parts) / len(r)
        return np.concatenate([w for w, _ in parts])[:, :self.k].reshape(-1)

    def _decode(self, r, p):
        word, total = r.copy(), 0
        Hf = self.H.T.astype(np.float32)
        bad = lambda w: ((w.astype(np.float32) @ Hf).astype(np.int64) & 1).any(1)
        todo = np.flatnonzero(bad(r))
        L = np.float32(np.log((1 - p) / p)) if p > 0 else np.float32(30)
        llr = L * (1 - 2 * r[todo].astype(np.float32))
        q = llr[:, self.edge_var]
        for _ in range(self.max_iter):
            if not len(todo):
                break
            total += len(todo)
            one = np.ones((len(todo), 1), np.float32)
            t = np.concatenate([np.tanh(q / 2), one], 1)[:, self.by_check]
            # Product of all the other edges of each check: prefix * suffix.
            d = t.shape[2]
            out = np.ones_like(t)
            for i in range(1, d):
                out[:, :, i] = out[:, :, i - 1] * t[:, :, i - 1]
            suffix = np.ones(t.shape[:2], np.float32)
            for i in range(d - 1, -1, -1):
                out[:, :, i] *= suffix
                suffix = suffix * t[:, :, i]
            u = out.reshape(len(todo), -1)[:, self.slot]
            u = 2 * np.arctanh(np.clip(u, -0.9999998, 0.9999998))
            post = llr + np.concatenate([u, 0 * one], 1)[:, self.by_var].sum(2)
            word[todo] = post < 0
            keep = bad(word[todo])
            q = (post[:, self.edge_var] - u)[keep]
            llr, todo = llr[keep], todo[keep]
        return word, total


def load_matrix(n, k):
    if (n, k) == (28, 16):
        return short_matrix()
    key = f"{n}_{k}"
    store = dict(np.load(CACHE)) if CACHE.exists() else {}
    if key + "_H" not in store:
        store[key + "_H"], store[key + "_A"] = sparse_matrix(n, n - k, seed=404)
        np.savez_compressed(CACHE, **store)
    return store[key + "_H"], store[key + "_A"]


# Same rate 4/7 as Hamming (7,4), increasing block length.
EQUAL_RATE = [(28, 16), (112, 64), (448, 256), (896, 512)]
# k = 512 codes with different rates, used as the UEP building blocks.
UEP_LDPC = [(2048, 512), (1536, 512), (1024, 512), (896, 512), (768, 512), (640, 512)]
