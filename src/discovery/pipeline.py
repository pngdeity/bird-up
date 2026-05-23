"""
Orchestrator: wire all 6 discovery components together.

This is the ONLY file that imports across components.
Every other file imports only from models.py + stdlib + (optional) pikepdf.

Usage:
  python -m src.discovery.pipeline --pdf path/to/file.pdf --output schema.json
"""

import argparse
import sys
from pathlib import Path
from collections import defaultdict

import pikepdf

from .models import (
    SampledPage,
    PageFingerprint,
    FileSchema,
)
from .page_sampler import PageSampler
from .fingerprinter import PageFingerprinter
from .type_discoverer import TypeDiscoverer
from .characterizer import TypeCharacterizer
from .arrangement import ArrangementDetector
from .schema_writer import SchemaWriter


class DiscoveryPipeline:
    """
    Full discovery pipeline for a single PDF.

    Components are injected via __init__ for testability.
    Each component is stateless — the pipeline is the only
    object with mutable run state.
    """

    def __init__(
        self,
        pdf_path: str,
        output_path: str,
        sampler: PageSampler | None = None,
        fingerprinter: PageFingerprinter | None = None,
        discoverer: TypeDiscoverer | None = None,
        characterizer: TypeCharacterizer | None = None,
        detector: ArrangementDetector | None = None,
        writer: SchemaWriter | None = None,
    ):
        self._pdf_path = pdf_path
        self._output_path = output_path
        self._sampler = sampler or PageSampler(1, 100)  # placeholder
        self._fingerprinter = fingerprinter or PageFingerprinter()
        self._discoverer = discoverer or TypeDiscoverer()
        self._characterizer = characterizer or TypeCharacterizer()
        self._detector = detector or ArrangementDetector()
        self._writer = writer or SchemaWriter()

        self._pdf: pikepdf.Pdf | None = None

    def run(self) -> FileSchema:
        self._pdf = pikepdf.open(self._pdf_path)
        total_pages = len(self._pdf.pages)
        self._sampler = PageSampler(total_pages)

        try:
            # 1. Sample pages
            page_indices = self._sampler.sample()

            # 2. Extract text and fingerprint each page
            sampled_pages = self._extract_and_fingerprint(page_indices)

            # 3. Discover page types
            discovery_result = self._discoverer.discover(sampled_pages)

            # 4. Characterize each type
            profiles = self._characterize_types(discovery_result)

            # 5. Detect arrangement
            arrangement = self._detector.detect(
                discovery_result, page_indices, total_pages
            )

            # 6. Build schema
            warnings = self._build_warnings(
                discovery_result, profiles
            )
            verdict = self._determine_verdict(discovery_result)

            file_name = Path(self._pdf_path).name
            schema = FileSchema(
                file_name=file_name,
                total_pages=total_pages,
                types=profiles,
                arrangement=arrangement,
                warnings=warnings,
                verdict=verdict,
                unknown_pages=len(discovery_result.unclassified_pages),
            )

            self._writer.write(schema, self._output_path)
            return schema

        finally:
            self._pdf.close()

    # ── stage 2: extract + fingerprint ──────────────────────────

    def _extract_and_fingerprint(
        self, page_indices: list[int]
    ) -> list[SampledPage]:
        sampled: list[SampledPage] = []
        assert self._pdf is not None

        for idx in page_indices:
            try:
                page = self._pdf.pages[idx]
                text_blocks = self._extract_text_blocks(page)
                fingerprint = self._fingerprinter.fingerprint(text_blocks)
                sampled.append(
                    SampledPage(
                        page_number=idx + 1,  # 1-based
                        fingerprint=fingerprint,
                        text_blocks=text_blocks,
                    )
                )
            except Exception:
                # Malformed page — skip with zero fingerprint
                sampled.append(
                    SampledPage(
                        page_number=idx + 1,
                        fingerprint=PageFingerprint(
                            has_uuid=False,
                            has_date=False,
                            has_timezone=False,
                            has_star_marker=False,
                            has_small_enum=False,
                            has_agency=False,
                            has_integer=False,
                            has_free_text=False,
                            text_block_count=0,
                            unique_text_ratio=0.0,
                            avg_text_length=0.0,
                        ),
                        text_blocks=[],
                    )
                )

        return sampled

    @staticmethod
    def _extract_text_blocks(
        page: pikepdf.Page,
    ) -> list[tuple[float, float, list[str]]]:
        """
        Extract (x, y, [strings]) tuples from a page's content stream.

        Uses the same tokenizer approach as the existing PoC scripts.
        Tracks Tm operators for position, extracts TJ arrays for text.
        """
        raw = DiscoveryPipeline._get_raw_content(page)
        tokens = DiscoveryPipeline._tokenize(raw)

        blocks: list[tuple[float, float, list[str]]] = []
        tm_x: float = 0.0
        tm_y: float = 0.0
        i = 0
        n = len(tokens)

        while i < n:
            ttype, tval = tokens[i]

            # Track text matrix
            if ttype == "operator" and tval == "Tm":
                nums: list[float] = []
                for j in range(i - 1, max(i - 7, -1), -1):
                    if tokens[j][0] == "number":
                        nums.append(float(tokens[j][1]))
                        if len(nums) == 6:
                            break
                if len(nums) == 6:
                    nums.reverse()
                    tm_x = nums[4]
                    tm_y = nums[5]

            # Extract TJ arrays
            if ttype == "operator" and tval == "TJ":
                strings: list[str] = []
                for j in range(i - 1, -1, -1):
                    if tokens[j][0] == "string":
                        strings.insert(0, tokens[j][1])
                    elif tokens[j][0] == "hex_string":
                        try:
                            raw_hex = bytes.fromhex(tokens[j][1])
                            if len(raw_hex) >= 2 and raw_hex[0] == 0:
                                decoded = raw_hex.decode(
                                    "utf-16-be", errors="replace"
                                )
                            else:
                                decoded = raw_hex.decode(
                                    "latin-1", errors="replace"
                                )
                            strings.insert(0, decoded)
                        except (ValueError, UnicodeDecodeError):
                            pass
                    elif tokens[j][0] == "array_start":
                        break

                blocks.append((tm_x, tm_y, strings))

            i += 1

        return blocks

    @staticmethod
    def _get_raw_content(page: pikepdf.Page) -> bytes:
        contents = page.Contents
        if isinstance(contents, pikepdf.Array):
            return b"".join(s.read_bytes() for s in contents)
        return contents.read_bytes()

    @staticmethod
    def _tokenize(raw: bytes) -> list[tuple[str, str]]:
        """
        Tokenize a PDF content stream into (type, value) pairs.

        Types: 'string', 'number', 'name', 'operator',
               'array_start', 'array_end', 'dict_start', 'dict_end',
               'hex_string'
               'comment' (discarded)
        """
        tokens: list[tuple[str, str]] = []
        i = 0
        n = len(raw)

        while i < n:
            b = raw[i]

            # Whitespace
            if b in (0, 9, 10, 12, 13, 32):
                i += 1
                continue

            # Comment
            if b == 0x25:
                j = i + 1
                while j < n and raw[j] not in (10, 13):
                    j += 1
                i = j
                continue

            # String literal (balanced parens)
            if b == 0x28:
                depth = 1
                j = i + 1
                while j < n and depth > 0:
                    if raw[j] == 0x28 and not (
                        j > i + 1 and raw[j - 1] == 0x5C
                    ):
                        depth += 1
                    elif raw[j] == 0x29 and not (
                        j > i + 1 and raw[j - 1] == 0x5C
                    ):
                        depth -= 1
                    j += 1
                text = raw[i + 1 : j - 1].decode("latin-1", errors="replace")
                tokens.append(("string", text))
                i = j
                continue

            # Array
            if b == 0x5B:
                tokens.append(("array_start", "["))
                i += 1
                continue
            if b == 0x5D:
                tokens.append(("array_end", "]"))
                i += 1
                continue

            # Name
            if b == 0x2F:
                j = i + 1
                while j < n and raw[j] not in (
                    0, 9, 10, 12, 13, 32, 0x28, 0x29, 0x3C,
                    0x3E, 0x5B, 0x5D, 0x7B, 0x7D, 0x2F, 0x25,
                ):
                    j += 1
                tokens.append(
                    ("name", raw[i:j].decode("latin-1", errors="replace"))
                )
                i = j
                continue

            # Dict
            if b == 0x3C and i + 1 < n and raw[i + 1] == 0x3C:
                tokens.append(("dict_start", "<<"))
                i += 2
                continue
            if b == 0x3E and i + 1 < n and raw[i + 1] == 0x3E:
                tokens.append(("dict_end", ">>"))
                i += 2
                continue

            # Hex string
            if b == 0x3C:
                j = i + 1
                while j < n and raw[j] != 0x3E:
                    j += 1
                tokens.append(
                    (
                        "hex_string",
                        raw[i + 1 : j].decode("latin-1", errors="replace"),
                    )
                )
                i = j + 1
                continue

            # Number or operator
            is_num = b in range(0x30, 0x3A) or b in (0x2B, 0x2D, 0x2E)
            j = i
            while j < n and raw[j] not in (
                0, 9, 10, 12, 13, 32, 0x28, 0x29, 0x3C, 0x3E,
                0x5B, 0x5D, 0x7B, 0x7D, 0x2F, 0x25,
            ):
                j += 1
            raw2 = raw[i:j].decode("latin-1", errors="replace")
            try:
                if is_num:
                    float(raw2)
                    tokens.append(("number", raw2))
                else:
                    tokens.append(("operator", raw2))
            except ValueError:
                tokens.append(("operator", raw2))
            i = j

        return tokens

    # ── stage 4: characterization ────────────────────────────────

    def _characterize_types(
        self, discovery_result
    ) -> list:
        profiles = []
        for group in discovery_result.groups:
            profile = self._characterizer.characterize(group)
            profiles.append(profile)
        return profiles

    # ── warnings ─────────────────────────────────────────────────

    @staticmethod
    def _build_warnings(
        discovery_result, profiles
    ) -> list[str]:
        warnings: list[str] = []

        for profile in profiles:
            for col in profile.columns:
                if col.presence == "intermittent":
                    warnings.append(
                        f"Type {profile.type_id} ({profile.semantic_label}): "
                        f"column '{col.name}' is intermittent "
                        f"(appears on {col.appearance_rate:.0%} of pages)"
                    )

        unknown = len(discovery_result.unclassified_pages)
        total = discovery_result.total_pages_sampled
        if unknown > 0:
            pct = unknown / max(total, 1)
            warnings.append(
                f"{unknown}/{total} pages ({pct:.0%}) could not be classified"
            )

        return warnings

    @staticmethod
    def _determine_verdict(discovery_result) -> str:
        total = discovery_result.total_pages_sampled
        unknown = len(discovery_result.unclassified_pages)

        if total == 0:
            return "no_go"

        unknown_pct = unknown / total
        if unknown_pct > 0.10:
            return "no_go"
        if unknown_pct > 0.02:
            return "needs_review"
        if discovery_result.total_types_found == 0:
            return "no_go"

        return "needs_review"  # Always needs human review before extraction


# ── CLI entry point ─────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Discover page types and column schema from a PDF"
    )
    parser.add_argument(
        "--pdf", required=True, help="Path to input PDF"
    )
    parser.add_argument(
        "--output", default="schema.json", help="Path to output schema JSON"
    )
    parser.add_argument(
        "--samples", type=int, default=100, help="Number of pages to sample"
    )
    args = parser.parse_args()

    pipeline = DiscoveryPipeline(
        pdf_path=args.pdf,
        output_path=args.output,
    )
    # Override sampler with user-specified sample count
    import pikepdf
    with pikepdf.open(args.pdf) as pdf:
        total = len(pdf.pages)
    pipeline._sampler = PageSampler(total, args.samples)

    schema = pipeline.run()

    print(f"File: {schema.file_name}")
    print(f"Total pages: {schema.total_pages}")
    print(f"Types discovered: {len(schema.types)}")
    for t in schema.types:
        print(f"  Type {t.type_id}: {t.semantic_label} "
              f"({t.estimated_page_count} sampled pages, "
              f"{t.rows_per_page} rows/page)")
        for c in t.columns:
            print(f"    {c.name}: x={c.x_min}-{c.x_max} ({c.data_type}, {c.presence})")
    print(f"Arrangement: {schema.arrangement.kind.name}")
    print(f"Verdict: {schema.verdict}")
    print(f"Warnings: {len(schema.warnings)}")
    for w in schema.warnings[:5]:
        print(f"  - {w}")
    print(f"Output: {args.output}")


if __name__ == "__main__":
    main()
