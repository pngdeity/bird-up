"""
Group sampled pages into distinct types via boolean fingerprint hashing.

Pages with identical boolean fingerprint bitmaps are initially grouped together.
After the initial pass, groups that share the same structural signature
(same constant-column x-positions) are merged into a single type. This handles
page types where intermittent columns cause different boolean fingerprints
(e.g., Set B pages with various optional integer columns).

This is intentionally simpler than k-means clustering. If real data
requires more nuanced discrimination, swap the grouping logic here without
changing the TypeDiscoveryResult output contract.
"""

from collections import defaultdict

from .models import (
    SampledPage,
    PageTypeGroup,
    TypeDiscoveryResult,
)

# Tolerance for two x-positions to be considered the same column
_X_COLUMN_TOLERANCE: float = 2.0

# Threshold for a column to be considered "constant" (present on this % of pages)
_CONSTANT_COLUMN_THRESHOLD: float = 0.80

# Jaccard threshold for two constant-column sets to be the same type
_JACCARD_THRESHOLD: float = 0.90

# Threshold for a column to be "intermittent" in subset-merge check
_INTERMITTENT_THRESHOLD: float = 0.85


class TypeDiscoverer:
    """
    Groups SampledPages into PageTypeGroups.

    Stage 1: Bitmap hashing — pages with identical boolean fingerprints
             are grouped together.
    Stage 2: Structural merging — groups that share the same constant
             column x-positions are merged. This collapses groups that
             differ only in intermittent column presence.
    """

    def discover(
        self, sampled_pages: list[SampledPage]
    ) -> TypeDiscoveryResult:
        if not sampled_pages:
            return TypeDiscoveryResult(
                strategy="bitmap_hashing",
                groups=[],
                total_pages_sampled=0,
                total_types_found=0,
                unclassified_pages=[],
            )

        # Stage 1: Primary grouping by bitmap
        bitmap_map: dict[int, list[SampledPage]] = defaultdict(list)
        for sp in sampled_pages:
            bitmap_map[sp.fingerprint.bitmap].append(sp)

        groups: list[PageTypeGroup] = []
        type_id = 0
        for bitmap, pages in bitmap_map.items():
            groups.append(
                PageTypeGroup(
                    type_id=type_id,
                    bitmap=bitmap,
                    sampled_pages=pages,
                )
            )
            type_id += 1

        # Stage 2: Merge structurally compatible groups
        groups = self._merge_by_structure(groups)

        # Unclassified: pages with zero bitmap (empty text)
        unclassified: list[SampledPage] = []
        all_classified: set[int] = set()
        for g in groups:
            for sp in g.sampled_pages:
                all_classified.add(id(sp))
        for sp in sampled_pages:
            if sp.fingerprint.bitmap == 0 and id(sp) not in all_classified:
                unclassified.append(sp)

        return TypeDiscoveryResult(
            strategy="bitmap_hashing",
            groups=groups,
            total_pages_sampled=len(sampled_pages),
            total_types_found=len(groups),
            unclassified_pages=unclassified,
        )

    def _merge_by_structure(
        self, groups: list[PageTypeGroup]
    ) -> list[PageTypeGroup]:
        """
        Merge groups that share the same structural signature.

        Two groups are structurally compatible if their constant-column
        x-positions overlap. Constant columns are those present on >=80%
        of pages in the group. Intermittent columns are ignored for
        compatibility — they're the same page type with optional fields.
        """
        if len(groups) <= 1:
            return groups

        # Compute structural signature for each group
        signatures: list[frozenset[int]] = []
        for group in groups:
            sig = self._compute_structural_signature(group)
            signatures.append(sig)

        # Union-find merge compatible groups
        parent = list(range(len(groups)))

        def find(i: int) -> int:
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i

        def union(i: int, j: int) -> None:
            ri, rj = find(i), find(j)
            if ri != rj:
                parent[ri] = rj

        for i in range(len(groups)):
            for j in range(i + 1, len(groups)):
                if self._signatures_compatible(signatures[i], signatures[j]):
                    union(i, j)

        # Collect merged groups from first pass
        merged_map: dict[int, list[PageTypeGroup]] = defaultdict(list)
        for i, group in enumerate(groups):
            root = find(i)
            merged_map[root].append(group)

        # Post-Jaccard subset merge: catch the case where two groups
        # are the same type but sampling artifacts gave one a larger
        # constant set. If group A's constants ⊆ group B's ALL columns,
        # and B's extra columns are intermittent, merge them.
        merged_list = list(merged_map.values())
        signatures_all = []
        all_column_sets = []
        for comp in merged_list:
            sig = self._compute_structural_signature(comp[0])
            for g in comp[1:]:
                sig |= self._compute_structural_signature(g)
            signatures_all.append(frozenset(sig))
            acs = self._compute_all_column_set(comp[0])
            for g in comp[1:]:
                acs |= self._compute_all_column_set(g)
            all_column_sets.append(acs)

        parent2 = list(range(len(merged_list)))
        for i in range(len(merged_list)):
            for j in range(i + 1, len(merged_list)):
                sig_i, sig_j = signatures_all[i], signatures_all[j]
                # Check if i's constants are a subset of j's all-columns
                if sig_i != sig_j and (
                    sig_i.issubset(all_column_sets[j])
                    and self._all_intermittent(merged_list[j][0], all_column_sets[j] - sig_i)
                ):
                    ri, rj = parent2[i], parent2[j]
                    if ri != rj:
                        parent2[ri] = rj
                elif sig_i != sig_j and (
                    sig_j.issubset(all_column_sets[i])
                    and self._all_intermittent(merged_list[i][0], all_column_sets[i] - sig_j)
                ):
                    ri, rj = parent2[i], parent2[j]
                    if ri != rj:
                        parent2[ri] = rj

        # Re-collect after subset merge
        final_map: dict[int, list[int]] = defaultdict(list)
        for i in range(len(merged_list)):
            root = parent2[i]
            final_map[root].append(i)

        result: list[PageTypeGroup] = []
        for type_id, (root, indices) in enumerate(sorted(final_map.items())):
            all_pages: list[SampledPage] = []
            bitmap_counter: dict[int, int] = defaultdict(int)
            for idx in indices:
                for g in merged_list[idx]:
                    all_pages.extend(g.sampled_pages)
                    bitmap_counter[g.bitmap] += g.page_count
            rep_bitmap = max(bitmap_counter.keys(), key=lambda k: bitmap_counter[k])
            result.append(
                PageTypeGroup(
                    type_id=type_id,
                    bitmap=rep_bitmap,
                    sampled_pages=all_pages,
                )
            )

        return result

    def _compute_structural_signature(
        self, group: PageTypeGroup
    ) -> frozenset[int]:
        """
        Compute the set of x-positions (rounded to nearest 0.5pt)
        for columns that appear on >= 80% of pages in this group.
        These are the "constant" columns — the structural backbone.
        """
        # Collect all (x, page_number) pairs
        x_page_map: dict[float, set[int]] = defaultdict(set)
        for sp in group.sampled_pages:
            for x, _y, strings in sp.text_blocks:
                if any(s.strip() for s in strings):
                    rounded = round(x * 2) / 2  # round to 0.5pt
                    x_page_map[rounded].add(sp.page_number)

        total_pages = group.page_count
        constant_xs: set[int] = set()
        for x_rounded, pages in x_page_map.items():
            if len(pages) / total_pages >= _CONSTANT_COLUMN_THRESHOLD:
                # Quantize to integer for compatibility comparison
                constant_xs.add(int(x_rounded))

        return frozenset(constant_xs)

    def _signatures_compatible(
        self, sig_a: frozenset[int], sig_b: frozenset[int]
    ) -> bool:
        """
        Two constant-column sets are the same page type if their
        Jaccard similarity is >= 0.90.

        Jaccard = |A ∩ B| / |A ∪ B|

        This correctly separates:
          - A{52,259,439,445} vs B{52,259} → Jaccard 0.50 → different
          - B{52,259} vs C{52,156,259} → Jaccard 0.67 → different
          - B{52,259} vs B'{52,259} → Jaccard 1.00 → same

        Intermittent columns that happen to be constant in one group
        but not another will produce low Jaccard values (good — avoids
        false merges). The post-Jaccard subset pass catches the case
        where sampling artifacts cause identical types to have
        slightly different constant sets.
        """
        if not sig_a or not sig_b:
            return False

        intersection = len(sig_a & sig_b)
        union = len(sig_a | sig_b)
        jaccard = intersection / union if union > 0 else 0.0
        return jaccard >= _JACCARD_THRESHOLD

    def _compute_all_column_set(
        self, group: PageTypeGroup
    ) -> frozenset[int]:
        """
        Compute the set of ALL x-positions that appear on any page
        in this group (not just constant columns). Used for
        post-Jaccard subset merging.
        """
        all_xs: set[int] = set()
        for sp in group.sampled_pages:
            for x, _y, strings in sp.text_blocks:
                if any(s.strip() for s in strings):
                    rounded = round(x * 2) / 2
                    all_xs.add(int(rounded))
        return frozenset(all_xs)

    def _all_intermittent(
        self, group: PageTypeGroup, columns: frozenset[int]
    ) -> bool:
        """
        Check whether EVERY column in `columns` is intermittent
        (present on < 85% of pages) in this group. Used to allow
        subset-merging when the extra columns an expanded group has
        are genuinely optional.
        """
        x_page_map: dict[float, set[int]] = defaultdict(set)
        for sp in group.sampled_pages:
            for x, _y, strings in sp.text_blocks:
                if any(s.strip() for s in strings):
                    rounded = round(x * 2) / 2
                    x_page_map[rounded].add(sp.page_number)

        total_pages = group.page_count
        for col_x in columns:
            presence = len(x_page_map.get(float(col_x), set())) / total_pages
            if presence >= _INTERMITTENT_THRESHOLD:
                return False
        return True
