"""Utility helpers for formatting, URL validation, Content-Range parsing, and file operations."""

from __future__ import annotations

import math
import os
import re
import shutil
from typing import Optional
from urllib.parse import urlparse

from src.constants import (
    ALLOWED_URL_SCHEMES,
    BYTES_PER_UNIT,
    CONTENT_RANGE_RANGE_PATTERN,
    CONTENT_RANGE_UNKNOWN_MARKER,
    CONTENT_RANGE_UNSATISFIED_PATTERN,
    DUPLICATE_FILENAME_TEMPLATE,
    DUPLICATE_START_INDEX,
    ETA_UNKNOWN_TEXT,
    MSG_RENAME_FAILED,
    MSG_RENAME_FILE_NOT_FOUND,
    MSG_RENAME_NOT_NEEDED,
    MSG_RENAME_SUCCESS,
    MSG_URL_EMPTY,
    MSG_URL_INVALID_HOST,
    MSG_URL_INVALID_SCHEME,
    MSG_URL_WHITESPACE,
    PARTIAL_EXTENSIONS,
    SECONDS_PER_DAY,
    SECONDS_PER_HOUR,
    SECONDS_PER_MINUTE,
    SIZE_UNITS,
    SPEED_SUFFIX,
    TIME_UNIT_DAY,
    TIME_UNIT_HOUR,
    TIME_UNIT_MINUTE,
    TIME_UNIT_SECOND,
    ZERO_BYTES,
    ZERO_SPEED,
)
from src.models import ContentRangeInfo

_CONTENT_RANGE_RANGE_RE = re.compile(CONTENT_RANGE_RANGE_PATTERN, re.IGNORECASE)
_CONTENT_RANGE_UNSATISFIED_RE = re.compile(CONTENT_RANGE_UNSATISFIED_PATTERN, re.IGNORECASE)


def _format_size_value(num_bytes: float) -> str:
    """Format a non-negative byte count into a human-readable string."""
    if math.isnan(num_bytes) or math.isinf(num_bytes) or num_bytes <= ZERO_SPEED:
        return f"{ZERO_BYTES} {SIZE_UNITS[0]}"

    value = float(num_bytes)
    unit_index = 0
    max_index = len(SIZE_UNITS) - 1

    while value >= BYTES_PER_UNIT and unit_index < max_index:
        value /= BYTES_PER_UNIT
        unit_index += 1

    if unit_index == 0:
        return f"{int(value)} {SIZE_UNITS[unit_index]}"
    return f"{value:.2f} {SIZE_UNITS[unit_index]}"


def format_bytes(num_bytes: int) -> str:
    """Format an integer byte count into a human-readable size string (e.g., '12.45 MB')."""
    safe_bytes = max(ZERO_BYTES, num_bytes)
    return _format_size_value(float(safe_bytes))


def format_speed(bytes_per_sec: float) -> str:
    """Format a transfer speed in bytes/sec into a human-readable string (e.g., '12.45 MB/s')."""
    return f"{_format_size_value(bytes_per_sec)}{SPEED_SUFFIX}"


def format_eta(seconds: Optional[float]) -> str:
    """Format remaining time in seconds into a readable Turkish duration string."""
    if seconds is None or math.isnan(seconds) or math.isinf(seconds) or seconds < ZERO_SPEED:
        return ETA_UNKNOWN_TEXT

    total_seconds = int(round(seconds))
    days, remainder = divmod(total_seconds, SECONDS_PER_DAY)
    hours, remainder = divmod(remainder, SECONDS_PER_HOUR)
    minutes, secs = divmod(remainder, SECONDS_PER_MINUTE)

    parts: list[str] = []
    if days > 0:
        parts.append(f"{days} {TIME_UNIT_DAY}")
    if hours > 0 or days > 0:
        parts.append(f"{hours} {TIME_UNIT_HOUR}")
    if minutes > 0 or hours > 0 or days > 0:
        parts.append(f"{minutes} {TIME_UNIT_MINUTE}")
    parts.append(f"{secs} {TIME_UNIT_SECOND}")

    return " ".join(parts)


def validate_url(url: str) -> tuple[bool, str]:
    """Validate that a download URL is non-empty, uses HTTP/HTTPS, and has a valid host."""
    cleaned = url.strip()
    if not cleaned:
        return False, MSG_URL_EMPTY

    if any(ch.isspace() for ch in cleaned):
        return False, MSG_URL_WHITESPACE

    parsed = urlparse(cleaned)
    if parsed.scheme.lower() not in ALLOWED_URL_SCHEMES:
        return False, MSG_URL_INVALID_SCHEME

    if not parsed.netloc:
        return False, MSG_URL_INVALID_HOST

    return True, ""


def parse_content_range(header_value: Optional[str]) -> Optional[ContentRangeInfo]:
    """Parse an HTTP Content-Range header into a ContentRangeInfo instance.

    Supports:
    - ``bytes <start>-<end>/<total>``
    - ``bytes <start>-<end>/*``
    - ``bytes */<total>``
    - ``bytes */*``
    """
    if not header_value:
        return None

    range_match = _CONTENT_RANGE_RANGE_RE.match(header_value)
    if range_match:
        start = int(range_match.group(1))
        end = int(range_match.group(2))
        total_raw = range_match.group(3)
        total = None if total_raw == CONTENT_RANGE_UNKNOWN_MARKER else int(total_raw)

        if end < start:
            return None
        if total is not None and end >= total:
            return None

        return ContentRangeInfo(start=start, end=end, total=total, is_unsatisfied=False)

    unsatisfied_match = _CONTENT_RANGE_UNSATISFIED_RE.match(header_value)
    if unsatisfied_match:
        total_raw = unsatisfied_match.group(1)
        total = None if total_raw == CONTENT_RANGE_UNKNOWN_MARKER else int(total_raw)
        return ContentRangeInfo(start=None, end=None, total=total, is_unsatisfied=True)

    return None


def has_partial_extension(file_path: str) -> bool:
    """Return True if the file path ends with a recognized temporary download extension."""
    lowered = file_path.lower()
    return any(lowered.endswith(ext) for ext in PARTIAL_EXTENSIONS)


def get_clean_target_path(file_path: str) -> str:
    """Strip a partial download extension and guarantee a non-colliding target path."""
    lowered = file_path.lower()
    stripped_path = file_path

    for ext in PARTIAL_EXTENSIONS:
        if lowered.endswith(ext):
            stripped_path = file_path[: -len(ext)]
            break

    if stripped_path == file_path or not os.path.basename(stripped_path):
        return file_path

    if not os.path.exists(stripped_path):
        return stripped_path

    directory = os.path.dirname(stripped_path)
    filename = os.path.basename(stripped_path)
    stem, suffix = os.path.splitext(filename)

    index = DUPLICATE_START_INDEX
    while True:
        candidate_name = DUPLICATE_FILENAME_TEMPLATE.format(
            stem=stem,
            index=index,
            suffix=suffix,
        )
        candidate_path = os.path.join(directory, candidate_name) if directory else candidate_name
        if not os.path.exists(candidate_path):
            return candidate_path
        index += 1


def rename_completed_file(file_path: str) -> tuple[bool, str, str]:
    """Safely remove a temporary download extension from a completed file without overwriting."""
    if not os.path.isfile(file_path):
        return False, file_path, MSG_RENAME_FILE_NOT_FOUND

    if not has_partial_extension(file_path):
        return True, file_path, MSG_RENAME_NOT_NEEDED

    target_path = get_clean_target_path(file_path)
    try:
        os.rename(file_path, target_path)
    except OSError as exc:
        return False, file_path, MSG_RENAME_FAILED.format(error=str(exc))

    return True, target_path, MSG_RENAME_SUCCESS.format(new_name=os.path.basename(target_path))


def get_free_disk_space(file_path: str) -> Optional[int]:
    """Return available free bytes on the filesystem containing file_path, or None on failure."""
    abs_path = os.path.abspath(file_path)
    target_dir = abs_path if os.path.isdir(abs_path) else os.path.dirname(abs_path)
    try:
        usage = shutil.disk_usage(target_dir)
        return usage.free
    except OSError:
        return None
