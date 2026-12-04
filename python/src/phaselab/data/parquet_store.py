"""1.7.3 Apache Parquet storage with PyArrow, Zstandard compression, and bounded chunking."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Iterable, TypeVar

import pyarrow as pa
import pyarrow.parquet as pq
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


def write_contracts_parquet(
    records: Iterable[T],
    output_path: Path,
    chunk_size: int = 10_000,
    overwrite: bool = False,
) -> tuple[Path, int]:
    """Write Pydantic contracts to Zstd-compressed Parquet in bounded chunks."""
    if output_path.exists() and not overwrite:
        raise FileExistsError(f"Refusing to overwrite existing Parquet artifact: {output_path}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = output_path.with_suffix(".parquet.tmp")

    writer: pq.ParquetWriter | None = None
    total_rows = 0
    buffer: list[dict] = []

    try:
        for rec in records:
            buffer.append(rec.model_dump(mode="json"))
            if len(buffer) >= chunk_size:
                table = pa.Table.from_pylist(buffer)
                if writer is None:
                    writer = pq.ParquetWriter(tmp_path, table.schema, compression="zstd")
                writer.write_table(table)
                total_rows += len(buffer)
                buffer.clear()

        if buffer:
            table = pa.Table.from_pylist(buffer)
            if writer is None:
                writer = pq.ParquetWriter(tmp_path, table.schema, compression="zstd")
            writer.write_table(table)
            total_rows += len(buffer)
            buffer.clear()
    finally:
        if writer is not None:
            writer.close()

    if total_rows == 0:
        raise ValueError("Cannot write empty Parquet dataset without schema")

    os.replace(tmp_path, output_path)
    return output_path, total_rows


def read_contracts_parquet(path: Path, model_cls: type[T]) -> list[T]:
    """Read and validate Pydantic contracts back from Parquet."""
    table = pq.read_table(path)
    return [model_cls.model_validate(row) for row in table.to_pylist()]
