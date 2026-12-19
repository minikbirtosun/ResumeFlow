"""Immutable data models for ResumeFlow download engine."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from src.constants import DownloadState


@dataclass(frozen=True)
class ContentRangeInfo:
    """Parsed representation of an HTTP Content-Range response header."""

    start: Optional[int]
    end: Optional[int]
    total: Optional[int]
    is_unsatisfied: bool


@dataclass(frozen=True)
class DownloadProgress:
    """Snapshot of current download progress for UI and callback consumers."""

    downloaded_bytes: int
    total_bytes: Optional[int]
    percentage: float
    speed_bytes_per_sec: float
    eta_seconds: Optional[float]
    state: DownloadState


@dataclass(frozen=True)
class DownloadResult:
    """Final outcome of a ResumableDownloader.run() execution."""

    state: DownloadState
    message: str
    downloaded_bytes: int
    total_bytes: Optional[int]
    file_path: str
    supports_resume: bool = True
