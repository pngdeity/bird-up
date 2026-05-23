"""
Write a FileSchema to a JSON file for consumption by the C# extraction pipeline.
"""

import json
from pathlib import Path

from .models import FileSchema, TypeProfile, ColumnInfo, ArrangementMap, ArrangementKind


class SchemaWriter:
    """
    Serialize a FileSchema to a JSON file.

    The output format is the contract between the Python discovery
    phase and the C# extraction phase. Schema changes must be
    coordinated between the two.
    """

    def write(self, schema: FileSchema, output_path: str) -> str:
        data = {
            "file": schema.file_name,
            "total_pages": schema.total_pages,
            "verdict": schema.verdict,
            "warnings": schema.warnings,
            "unknown_pages": schema.unknown_pages,
            "arrangement": self._serialize_arrangement(schema.arrangement),
            "page_types": self._serialize_types(schema.types),
        }

        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2))

        return str(path)

    def _serialize_arrangement(self, am: ArrangementMap) -> dict[str, object]:
        result: dict[str, object] = {
            "kind": am.kind.name,
            "confidence": am.confidence,
        }
        if am.blocks is not None:
            result["blocks"] = [
                {"start": b.start, "end": b.end, "type_id": b.type_id}
                for b in am.blocks
            ]
        if am.cycle_period is not None:
            result["cycle_period"] = am.cycle_period
        if am.cycle_pattern is not None:
            result["cycle_pattern"] = am.cycle_pattern
        return result

    def _serialize_types(
        self, types: list[TypeProfile]
    ) -> list[dict[str, object]]:
        return [
            {
                "type_id": t.type_id,
                "semantic_label": t.semantic_label,
                "estimated_page_count": t.estimated_page_count,
                "rows_per_page": t.rows_per_page,
                "has_header": t.has_header,
                "columns": [
                    {
                        "name": c.name,
                        "x_center": c.x_center,
                        "x_min": c.x_min,
                        "x_max": c.x_max,
                        "data_type": c.data_type,
                        "presence": c.presence,
                        "appearance_rate": c.appearance_rate,
                        "sample_values": c.sample_values,
                    }
                    for c in t.columns
                ],
            }
            for t in types
        ]
