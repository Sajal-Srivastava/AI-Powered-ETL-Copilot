"""File ingestion service — CSV, JSON, Parquet, Excel processing."""
from __future__ import annotations

import hashlib
import io
import json
import os
import uuid
from pathlib import Path
from typing import BinaryIO

import structlog

from app.config import settings
from app.core.exceptions import ValidationError

log = structlog.get_logger(__name__)

SUPPORTED_FORMATS = {"csv", "json", "parquet", "xlsx", "xls"}


class IngestionService:
    """Handles file upload, schema inference, and sample data extraction."""

    def __init__(self) -> None:
        self._upload_dir = Path(settings.UPLOAD_DIR)
        self._upload_dir.mkdir(parents=True, exist_ok=True)

    async def process_upload(
        self,
        file_content: bytes,
        filename: str,
        owner_id: uuid.UUID,
    ) -> dict:
        """Process an uploaded file: save, infer schema, extract sample."""
        ext = Path(filename).suffix.lstrip(".").lower()
        if ext not in SUPPORTED_FORMATS:
            raise ValidationError(
                f"Unsupported file format: .{ext}. "
                f"Supported: {', '.join(SUPPORTED_FORMATS)}"
            )

        if len(file_content) > settings.max_upload_size_bytes:
            raise ValidationError(
                f"File exceeds maximum size of {settings.MAX_UPLOAD_SIZE_MB}MB."
            )

        # Save file with unique name
        file_id = uuid.uuid4()
        safe_name = f"{file_id}_{self._sanitize_filename(filename)}"
        file_path = self._upload_dir / str(owner_id) / safe_name
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_bytes(file_content)

        # Infer schema and get stats
        schema_info = self._infer_schema(file_content, ext)

        # Compute content hash for drift detection
        content_hash = hashlib.sha256(file_content).hexdigest()

        return {
            "file_id": str(file_id),
            "file_path": str(file_path),
            "filename": filename,
            "format": ext,
            "file_size_bytes": len(file_content),
            "schema": schema_info["schema"],
            "schema_hash": content_hash[:16],
            "row_count": schema_info["row_count"],
            "column_count": schema_info["column_count"],
            "sample_rows": schema_info["sample_rows"],
            "content_hash": content_hash,
        }

    def _infer_schema(self, content: bytes, ext: str) -> dict:
        """Infer column names and types from file content."""
        try:
            import pandas as pd

            buf = io.BytesIO(content)
            if ext == "csv":
                df = pd.read_csv(buf, nrows=1000)
            elif ext == "json":
                df = pd.read_json(buf)
            elif ext == "parquet":
                df = pd.read_parquet(buf)
            elif ext in ("xlsx", "xls"):
                df = pd.read_excel(buf, nrows=1000)
            else:
                return {"schema": {}, "row_count": 0, "column_count": 0, "sample_rows": []}

            schema = {}
            for col in df.columns:
                dtype = str(df[col].dtype)
                null_count = int(df[col].isna().sum())
                schema[str(col)] = {
                    "type": self._pandas_to_sql_type(dtype),
                    "pandas_type": dtype,
                    "nullable": null_count > 0,
                    "null_count": null_count,
                    "sample_value": self._safe_sample(df[col]),
                }

            sample_rows = df.head(5).to_dict(orient="records")
            # Sanitize sample rows for JSON serialization
            sample_rows = json.loads(
                json.dumps(sample_rows, default=str)
            )

            return {
                "schema": schema,
                "row_count": len(df),
                "column_count": len(df.columns),
                "sample_rows": sample_rows,
            }
        except Exception as exc:
            log.error("schema_inference_failed", error=str(exc))
            return {"schema": {}, "row_count": 0, "column_count": 0, "sample_rows": []}

    def _pandas_to_sql_type(self, pandas_type: str) -> str:
        type_map = {
            "int64": "bigint",
            "int32": "integer",
            "float64": "double precision",
            "float32": "real",
            "bool": "boolean",
            "datetime64[ns]": "timestamp",
            "object": "text",
        }
        return type_map.get(pandas_type, "text")

    def _safe_sample(self, series) -> str | None:  # type: ignore[no-untyped-def]
        try:
            val = series.dropna().iloc[0]
            return str(val)
        except (IndexError, Exception):
            return None

    def _sanitize_filename(self, filename: str) -> str:
        """Remove path components and suspicious characters."""
        name = Path(filename).name
        safe = "".join(c for c in name if c.isalnum() or c in "._- ")
        return safe[:100]
