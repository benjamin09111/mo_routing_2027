"""Random stream that reproduces MATLAB ``RandStream('mt19937ar', 'Seed', s)``.

Both MATLAB and NumPy's legacy ``RandomState`` implement the Mersenne Twister
MT19937 with the reference ``init_genrand`` seeding and 53-bit doubles
(``genrand_res53``), so ``rand`` is bit-identical. The integer functions were
identified empirically against MATLAB R2026a (validation/v4_rng_check):

* ``rand(s)``, ``rand(s, k, 1)``  -> k consecutive doubles
* ``randperm(s, n)``             -> indices that sort n doubles ascending
* ``randi(s, k)``                -> ceil(rand * k); consumes one double even if k = 1

Use :class:`MatlabRandStream` to replicate MATLAB runs exactly; the software
may use any seed.
"""

from __future__ import annotations

import numpy as np


class MatlabRandStream:
    def __init__(self, seed: int):
        self._rs = np.random.RandomState(int(seed))

    def rand(self, k: int | None = None):
        """One double, or a vector of k doubles (MATLAB rand(s) / rand(s, k, 1))."""
        return self._rs.random_sample() if k is None else self._rs.random_sample(k)

    def randperm(self, n: int) -> np.ndarray:
        """0-based permutation of range(n) (MATLAB randperm(s, n) minus 1)."""
        return np.argsort(self._rs.random_sample(n), kind="stable")

    def randi(self, imax: int, k: int | None = None):
        """Integer(s) in 1..imax (MATLAB randi(s, imax) / randi(s, imax, k, 1)), 1-based."""
        if k is None:
            return int(np.ceil(self._rs.random_sample() * imax))
        return np.ceil(self._rs.random_sample(k) * imax).astype(int)

    def randperm_k(self, n: int, k: int) -> np.ndarray:
        """0-based MATLAB randperm(s, n, k), replicated for k <= n / 4.

        MATLAB R2026a switches algorithm with k (probed with n = 65, see
        README.md, phase V6):
          * k <= n / 4: partial Fisher-Yates, k doubles: each draw picks j
            uniformly among the m remaining slots, outputs it and fills the
            hole with the last remaining value (replicated exactly);
          * n / 4 < k < n: another algorithm that consumes exactly 2k doubles
            (not identified; use skip_randperm_k to keep the stream aligned);
          * k = n: a full shuffle that consumes n - 1 doubles (not identified).
        MEJORA-4 uses k <= 5 of 75 and the single-gateway sensors for n <= 16
        fall in the replicated case.
        """
        if not 0 < k <= n / 4:
            raise NotImplementedError("MATLAB randperm(n, k) is replicated only for k <= n/4")
        arr = list(range(n))
        out = []
        m = n
        for _ in range(k):
            j = int(np.floor(self._rs.random_sample() * m))
            out.append(arr[j])
            arr[j] = arr[m - 1]
            m -= 1
        return np.array(out, dtype=int)

    def skip_randperm_k(self, n: int, k: int) -> None:
        """Advance the stream as MATLAB randperm(s, n, k) does, without the result."""
        if k <= n / 4:
            self.randperm_k(n, k)
        elif k < n:
            self._rs.random_sample(2 * k)
        else:
            self._rs.random_sample(n - 1)
