"""Burst-error (fading) channel and interleaver for experiment E7.

Gilbert-Elliott channel: the link is either GOOD (few errors) or BAD (a deep
fade, many errors). It stays in each state for a random time, so errors come
in bursts, as on a drone link when the aircraft turns or flies behind an
obstacle. The parameters are chosen so that the AVERAGE error rate equals the
BSC value p; only the clustering of the errors differs.

Interleaver: the sender transmits the coded bits in a pseudo-random order
known to both sides; the receiver puts them back. A burst then hits bits of
many different codewords instead of one codeword.
"""
import numpy as np


class GilbertElliott:
    def __init__(self, p, burst=100, p_bad=0.5, good_share=0.1):
        """p: average error rate.  burst: mean length of a fade in bits.
        p_bad: error rate inside a fade (0.5 = the bits are pure guesses).
        good_share: error rate outside fades, as a fraction of p."""
        self.p, self.burst = p, burst
        self.p_good, self.p_bad = good_share * p, p_bad
        self.pi_bad = (p - self.p_good) / (p_bad - self.p_good)     # share of time in a fade
        self.p_bg = 1 / burst                                          # bad -> good per bit
        self.p_gb = self.pi_bad / (1 - self.pi_bad) * self.p_bg        # good -> bad per bit

    def states(self, n, rng):
        """True where the channel is in a fade. Runs alternate good / bad."""
        bad = rng.random() < self.pi_bad
        cycle = 1 / self.p_gb + 1 / self.p_bg
        lengths = []
        total = 0
        while total < n:
            m = int(2 * (n - total) / cycle) + 16
            g = rng.geometric(self.p_gb, m)
            b = rng.geometric(self.p_bg, m)
            pair = np.column_stack([b, g] if bad else [g, b]).reshape(-1)
            lengths.append(pair)
            total += pair.sum()
        lengths = np.concatenate(lengths)
        lengths = lengths[:np.searchsorted(np.cumsum(lengths), n) + 1]
        flags = np.zeros(len(lengths), bool)
        flags[0 if bad else 1::2] = True
        return np.repeat(flags, lengths)[:n]

    def errors(self, n, rng):
        bad = self.states(n, rng)
        return rng.random(n) < np.where(bad, self.p_bad, self.p_good), bad


def interleave_errors(errors, seed=404):
    """Error pattern seen by the coded bits when they are sent in a shuffled order.

    The bit sent at time t is coded bit perm[t]; it receives errors[t].
    The permutation depends only on the number of bits, so both sides know it.
    """
    n = errors.size
    perm = np.random.default_rng([seed, n]).permutation(n)
    out = np.empty_like(errors)
    out[perm] = errors
    return out
