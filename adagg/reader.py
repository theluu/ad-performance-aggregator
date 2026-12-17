from collections.abc import Iterator
import multiprocessing
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import BinaryIO

from adagg.aggregate import AggregationResult, aggregate_lines

DEFAULT_CHUNK_BYTES = 64 * 1024 * 1024
READ_BUFFER_BYTES = 1024 * 1024


def _byte_ranges(path: Path, chunk_bytes: int) -> list[tuple[int, int]]:
    """Split the file into [start, end) ranges whose boundaries fall right after a newline."""
    size = path.stat().st_size
    if size == 0:
        return []
    boundaries = [0]
    with path.open("rb") as handle:
        position = chunk_bytes
        while position < size:
            handle.seek(position - 1)
            handle.readline()
            aligned = handle.tell()
            if aligned >= size:
                break
            if aligned > boundaries[-1]:
                boundaries.append(aligned)
            position = max(aligned, position) + chunk_bytes
    boundaries.append(size)
    return list(zip(boundaries, boundaries[1:], strict=False))


def _aggregate_range(path: Path, start: int, end: int) -> AggregationResult:
    with path.open("rb", buffering=READ_BUFFER_BYTES) as handle:
        handle.seek(start)
        lines = (
            raw.decode("utf-8", errors="replace") for raw in _limited_lines(handle, end - start)
        )
        return aggregate_lines(lines, has_header=start == 0)


def _limited_lines(handle: BinaryIO, remaining: int) -> Iterator[bytes]:
    while remaining > 0:
        line = handle.readline()
        if not line:
            return
        remaining -= len(line)
        yield line


def aggregate_file(
    path: Path, workers: int = 1, chunk_bytes: int = DEFAULT_CHUNK_BYTES
) -> AggregationResult:
    """Aggregate a CSV file by streaming byte ranges, optionally across worker processes."""
    ranges = _byte_ranges(path, max(1, chunk_bytes))
    merged = AggregationResult()
    if workers <= 1 or len(ranges) <= 1:
        for start, end in ranges:
            merged.merge(_aggregate_range(path, start, end))
        return merged
    spawn = multiprocessing.get_context("spawn")
    with ProcessPoolExecutor(max_workers=workers, mp_context=spawn) as pool:
        futures = [pool.submit(_aggregate_range, path, start, end) for start, end in ranges]
        for future in futures:
            merged.merge(future.result())
    return merged
