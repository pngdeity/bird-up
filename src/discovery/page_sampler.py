"""
Logarithmic page sampling from a PDF.
Pure computation — no PDF I/O.
"""

import math
from .models import PageFingerprint


class PageSampler:
    """
    Selects page indices from a PDF using logarithmic spacing.

    The algorithm distributes samples evenly across the page range,
    with denser sampling near the start and end where type transitions
    are most likely. Given N total pages and a target sample count K,
    produces approximately K page numbers spaced logarithmically.
    """

    def __init__(self, total_pages: int, target_samples: int = 100):
        if total_pages < 1:
            raise ValueError(f"total_pages must be >= 1, got {total_pages}")
        if target_samples < 1:
            raise ValueError(f"target_samples must be >= 1, got {target_samples}")
        self._total = total_pages
        self._target = target_samples

    def sample(self) -> list[int]:
        """
        Return 0-based page indices to sample.

        For files with fewer pages than the target, returns every page.
        For large files, uses logarithmic spacing with:
        - Dense coverage of the first 5% and last 5% (type transitions)
        - Logarithmic spacing across the remaining range
        """
        if self._total <= self._target:
            return list(range(self._total))

        indices: set[int] = set()

        # Always include first 5 and last 5
        for i in range(min(5, self._total)):
            indices.add(i)
        for i in range(max(0, self._total - 5), self._total):
            indices.add(i)

        # Logarithmic spacing over the full range
        remaining = self._target - len(indices)
        if remaining > 0:
            ratio = self._total ** (1.0 / max(remaining, 1))
            for k in range(remaining):
                power = k * math.log(self._total) / max(remaining, 1)
                idx = int(math.exp(power))
                if idx >= self._total:
                    idx = self._total - 1
                indices.add(idx)

        # For each sample, also sample +1 and +2 (triplet detection,
        # helps identify page type transitions)
        extras: set[int] = set()
        for idx in indices:
            for offset in (1, 2):
                nxt = idx + offset
                if nxt < self._total:
                    extras.add(nxt)
        indices.update(extras)

        return sorted(indices)
