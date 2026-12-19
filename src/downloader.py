"""Core resumable HTTP download engine safe for 50GB+ files."""

from __future__ import annotations

import os
import threading
import time
from typing import BinaryIO, Callable, Optional

import requests

from src.constants import (
    ACCEPT_ENCODING_IDENTITY,
    BACKOFF_EXPONENT_BASE,
    CHUNK_SIZE_BYTES,
    CONNECT_TIMEOUT_SECONDS,
    DEFAULT_USER_AGENT,
    FILE_MODE_APPEND_BINARY,
    FLUSH_INTERVAL_BYTES,
    HEADER_ACCEPT_ENCODING,
    HEADER_CONTENT_LENGTH,
    HEADER_CONTENT_RANGE,
    HEADER_RANGE,
    HEADER_USER_AGENT,
    HTTP_OK,
    HTTP_PARTIAL_CONTENT,
    HTTP_RANGE_NOT_SATISFIABLE,
    HTTP_SERVER_ERROR_MAX,
    HTTP_SERVER_ERROR_MIN,
    MAX_RETRIES,
    MIN_FREE_SPACE_BUFFER_BYTES,
    MSG_ALREADY_COMPLETED_416,
    MSG_CONNECTING,
    MSG_DISK_OR_PERMISSION_ERROR,
    MSG_DOWNLOAD_CANCELLED,
    MSG_DOWNLOAD_COMPLETED,
    MSG_DOWNLOAD_PAUSED,
    MSG_DOWNLOAD_STARTED_KNOWN_TOTAL,
    MSG_DOWNLOAD_STARTED_UNKNOWN_TOTAL,
    MSG_EXPIRED_OR_ACCESS_DENIED,
    MSG_FILE_IS_DIRECTORY,
    MSG_FILE_NOT_FOUND,
    MSG_FILE_READ_SIZE_ERROR,
    MSG_INSUFFICIENT_DISK_SPACE,
    MSG_INVALID_CONTENT_RANGE,
    MSG_LOCAL_LARGER_THAN_REMOTE_416,
    MSG_MAX_RETRIES_EXCEEDED,
    MSG_MISMATCHED_CONTENT_RANGE,
    MSG_NETWORK_ERROR,
    MSG_PREMATURE_EOF,
    MSG_RANGE_NOT_SATISFIABLE_416,
    MSG_RESPONSE_EXCEEDED_RANGE,
    MSG_RESUME_UNSUPPORTED_200,
    MSG_RETRYING,
    MSG_SERVER_ERROR_RETRYABLE,
    MSG_UNEXPECTED_HTTP_STATUS,
    NON_RETRYABLE_EXPIRED_STATUS_CODES,
    NON_RETRYABLE_OS_ERRNOS,
    PERCENTAGE_MAX,
    PERCENTAGE_MIN,
    PROGRESS_UPDATE_INTERVAL_SECONDS,
    RANGE_HEADER_TEMPLATE,
    READ_TIMEOUT_SECONDS,
    RETRY_BASE_DELAY_SECONDS,
    RETRY_MAX_DELAY_SECONDS,
    RETRY_POLL_INTERVAL_SECONDS,
    RETRYABLE_STATUS_CODES,
    SPEED_SMOOTHING_ALPHA,
    ZERO_BYTES,
    ZERO_SPEED,
    DownloadState,
    LogLevel,
)
from src.models import ContentRangeInfo, DownloadProgress, DownloadResult
from src.utils import (
    format_bytes,
    get_free_disk_space,
    parse_content_range,
    validate_url,
)

ProgressCallback = Callable[[DownloadProgress], None]
LogCallback = Callable[[LogLevel, str], None]
StateChangeCallback = Callable[[DownloadState], None]


class ResumableDownloader:
    """Thread-safe, streaming HTTP Range resumable downloader for large files (50GB+)."""

    def __init__(
        self,
        file_path: str,
        url: str,
        on_progress: Optional[ProgressCallback] = None,
        on_log: Optional[LogCallback] = None,
        on_state_change: Optional[StateChangeCallback] = None,
        chunk_size: int = CHUNK_SIZE_BYTES,
        max_retries: int = MAX_RETRIES,
        connect_timeout: float = CONNECT_TIMEOUT_SECONDS,
        read_timeout: float = READ_TIMEOUT_SECONDS,
        retry_base_delay: float = RETRY_BASE_DELAY_SECONDS,
        retry_max_delay: float = RETRY_MAX_DELAY_SECONDS,
    ) -> None:
        self._file_path: str = file_path
        self._url: str = url.strip()
        self._on_progress: Optional[ProgressCallback] = on_progress
        self._on_log: Optional[LogCallback] = on_log
        self._on_state_change: Optional[StateChangeCallback] = on_state_change

        self._chunk_size: int = chunk_size
        self._max_retries: int = max_retries
        self._connect_timeout: float = connect_timeout
        self._read_timeout: float = read_timeout
        self._retry_base_delay: float = retry_base_delay
        self._retry_max_delay: float = retry_max_delay

        self._pause_event: threading.Event = threading.Event()
        self._cancel_event: threading.Event = threading.Event()
        self._state_lock: threading.Lock = threading.Lock()
        self._active_response: Optional[requests.Response] = None
        self._active_session: Optional[requests.Session] = None
        self._state: DownloadState = DownloadState.IDLE

    @property
    def is_paused(self) -> bool:
        """Return True if a pause has been requested."""
        return self._pause_event.is_set()

    @property
    def is_cancelled(self) -> bool:
        """Return True if a cancellation has been requested."""
        return self._cancel_event.is_set()

    @property
    def state(self) -> DownloadState:
        """Return the current DownloadState."""
        return self._state

    def _close_active_response(self) -> None:
        """Close the active streaming response to immediately unblock stalled socket reads."""
        with self._state_lock:
            response = self._active_response
            self._active_response = None
        if response is not None:
            try:
                response.close()
            except Exception:
                pass

    def pause(self) -> None:
        """Request a clean, thread-safe pause of the active download."""
        self._pause_event.set()
        self._close_active_response()

    def cancel(self) -> None:
        """Request a clean, thread-safe cancellation of the active download."""
        self._cancel_event.set()
        self._close_active_response()

    def _emit_log(self, level: LogLevel, message: str) -> None:
        if self._on_log is not None:
            self._on_log(level, message)

    def _set_state(self, new_state: DownloadState) -> None:
        if self._state != new_state:
            self._state = new_state
            if self._on_state_change is not None:
                self._on_state_change(new_state)

    def _emit_progress(
        self,
        downloaded_bytes: int,
        total_bytes: Optional[int],
        speed_bytes_per_sec: float,
        state: DownloadState,
    ) -> None:
        if self._on_progress is None:
            return

        percentage = self._calculate_percentage(downloaded_bytes, total_bytes)
        eta_seconds = self._calculate_eta(downloaded_bytes, total_bytes, speed_bytes_per_sec)
        snapshot = DownloadProgress(
            downloaded_bytes=downloaded_bytes,
            total_bytes=total_bytes,
            percentage=percentage,
            speed_bytes_per_sec=speed_bytes_per_sec,
            eta_seconds=eta_seconds,
            state=state,
        )
        self._on_progress(snapshot)

    @staticmethod
    def _calculate_percentage(downloaded_bytes: int, total_bytes: Optional[int]) -> float:
        if total_bytes is None or total_bytes <= ZERO_BYTES:
            return PERCENTAGE_MIN
        raw = (downloaded_bytes / total_bytes) * PERCENTAGE_MAX
        return max(PERCENTAGE_MIN, min(PERCENTAGE_MAX, raw))

    @staticmethod
    def _calculate_eta(
        downloaded_bytes: int,
        total_bytes: Optional[int],
        speed_bytes_per_sec: float,
    ) -> Optional[float]:
        if total_bytes is None or speed_bytes_per_sec <= ZERO_SPEED:
            return None
        remaining = max(ZERO_BYTES, total_bytes - downloaded_bytes)
        return remaining / speed_bytes_per_sec

    @staticmethod
    def _safe_flush_and_sync(file_handle: BinaryIO) -> None:
        """Flush Python buffers and sync file descriptor to disk safely."""
        try:
            file_handle.flush()
            os.fsync(file_handle.fileno())
        except OSError:
            pass

    @staticmethod
    def _is_non_retryable_os_error(exc: OSError) -> bool:
        """Return True for fatal disk/permission errors that should not be retried."""
        if isinstance(exc, (PermissionError, FileNotFoundError, IsADirectoryError)):
            return True
        return exc.errno in NON_RETRYABLE_OS_ERRNOS

    @staticmethod
    def _resolve_total_bytes(
        current_size: int,
        range_info: ContentRangeInfo,
        content_length_header: Optional[str],
    ) -> Optional[int]:
        """Determine total file size from Content-Range or Content-Length."""
        if range_info.total is not None:
            return range_info.total

        if content_length_header:
            try:
                remaining = int(content_length_header.strip())
                if remaining >= ZERO_BYTES:
                    return current_size + remaining
            except ValueError:
                return None

        return None

    def _finish_error(
        self,
        message: str,
        downloaded_bytes: int,
        total_bytes: Optional[int],
        supports_resume: bool = True,
        state: DownloadState = DownloadState.ERROR,
        log_level: LogLevel = LogLevel.ERROR,
    ) -> DownloadResult:
        self._set_state(state)
        self._emit_log(log_level, message)
        return DownloadResult(
            state=state,
            message=message,
            downloaded_bytes=downloaded_bytes,
            total_bytes=total_bytes,
            file_path=self._file_path,
            supports_resume=supports_resume,
        )

    def _finish_interrupted(
        self,
        downloaded_bytes: int,
        total_bytes: Optional[int],
    ) -> DownloadResult:
        if self._cancel_event.is_set():
            self._set_state(DownloadState.CANCELLED)
            self._emit_progress(downloaded_bytes, total_bytes, ZERO_SPEED, DownloadState.CANCELLED)
            self._emit_log(LogLevel.WARNING, MSG_DOWNLOAD_CANCELLED)
            return DownloadResult(
                state=DownloadState.CANCELLED,
                message=MSG_DOWNLOAD_CANCELLED,
                downloaded_bytes=downloaded_bytes,
                total_bytes=total_bytes,
                file_path=self._file_path,
                supports_resume=True,
            )

        message = MSG_DOWNLOAD_PAUSED.format(downloaded_size=format_bytes(downloaded_bytes))
        self._set_state(DownloadState.PAUSED)
        self._emit_progress(downloaded_bytes, total_bytes, ZERO_SPEED, DownloadState.PAUSED)
        self._emit_log(LogLevel.INFO, message)
        return DownloadResult(
            state=DownloadState.PAUSED,
            message=message,
            downloaded_bytes=downloaded_bytes,
            total_bytes=total_bytes,
            file_path=self._file_path,
            supports_resume=True,
        )

    def _finish_completed(
        self,
        downloaded_bytes: int,
        total_bytes: Optional[int],
        message: str,
    ) -> DownloadResult:
        final_total = total_bytes if total_bytes is not None else downloaded_bytes
        self._set_state(DownloadState.COMPLETED)
        self._emit_progress(downloaded_bytes, final_total, ZERO_SPEED, DownloadState.COMPLETED)
        self._emit_log(LogLevel.SUCCESS, message)
        return DownloadResult(
            state=DownloadState.COMPLETED,
            message=message,
            downloaded_bytes=downloaded_bytes,
            total_bytes=final_total,
            file_path=self._file_path,
            supports_resume=True,
        )

    def _wait_for_retry(
        self,
        attempt: int,
        reason: str,
        downloaded_bytes: int,
        total_bytes: Optional[int],
    ) -> Optional[DownloadResult]:
        """Wait with exponential backoff, aborting immediately on cancel/pause or max retries."""
        if self._cancel_event.is_set() or self._pause_event.is_set():
            return self._finish_interrupted(downloaded_bytes, total_bytes)

        if attempt > self._max_retries:
            message = MSG_MAX_RETRIES_EXCEEDED.format(
                max_retries=self._max_retries,
                reason=reason,
            )
            return self._finish_error(message, downloaded_bytes, total_bytes)

        delay = min(
            self._retry_base_delay * (BACKOFF_EXPONENT_BASE ** (attempt - 1)),
            self._retry_max_delay,
        )
        self._set_state(DownloadState.RETRYING)
        self._emit_progress(downloaded_bytes, total_bytes, ZERO_SPEED, DownloadState.RETRYING)
        self._emit_log(
            LogLevel.WARNING,
            MSG_RETRYING.format(
                reason=reason,
                delay=delay,
                attempt=attempt,
                max_retries=self._max_retries,
            ),
        )

        deadline = time.monotonic() + delay
        while True:
            if self._cancel_event.is_set() or self._pause_event.is_set():
                return self._finish_interrupted(downloaded_bytes, total_bytes)

            remaining = deadline - time.monotonic()
            if remaining <= ZERO_SPEED:
                return None

            wait_step = min(RETRY_POLL_INTERVAL_SECONDS, remaining)
            if self._cancel_event.wait(timeout=wait_step):
                return self._finish_interrupted(downloaded_bytes, total_bytes)

    def _read_local_file_size(self) -> tuple[Optional[int], Optional[str]]:
        """Safely read current file size on disk."""
        try:
            return os.path.getsize(self._file_path), None
        except OSError as exc:
            return None, MSG_FILE_READ_SIZE_ERROR.format(error=str(exc))

    def _handle_416_response(
        self,
        current_size: int,
        content_range_header: Optional[str],
    ) -> DownloadResult:
        """Handle HTTP 416 Range Not Satisfiable cleanly."""
        range_info = parse_content_range(content_range_header)
        if range_info is not None and range_info.total is not None:
            if range_info.total == current_size:
                message = MSG_ALREADY_COMPLETED_416.format(
                    total_size=format_bytes(range_info.total)
                )
                return self._finish_completed(current_size, range_info.total, message)

            if current_size > range_info.total:
                message = MSG_LOCAL_LARGER_THAN_REMOTE_416.format(
                    local_size=format_bytes(current_size),
                    remote_size=format_bytes(range_info.total),
                )
                return self._finish_error(message, current_size, range_info.total)

        return self._finish_error(MSG_RANGE_NOT_SATISFIABLE_416, current_size, None)

    def run(self) -> DownloadResult:
        """Execute the resumable download loop synchronously (intended for a worker thread)."""
        is_valid_url, url_error = validate_url(self._url)
        if not is_valid_url:
            return self._finish_error(url_error, ZERO_BYTES, None)

        if not os.path.exists(self._file_path):
            return self._finish_error(MSG_FILE_NOT_FOUND, ZERO_BYTES, None)

        if os.path.isdir(self._file_path) or not os.path.isfile(self._file_path):
            return self._finish_error(MSG_FILE_IS_DIRECTORY, ZERO_BYTES, None)

        initial_size, size_error = self._read_local_file_size()
        if initial_size is None:
            return self._finish_error(size_error or MSG_FILE_NOT_FOUND, ZERO_BYTES, None)

        attempt = 0
        total_bytes: Optional[int] = None
        ema_speed: float = ZERO_SPEED

        with requests.Session() as session:
            with self._state_lock:
                self._active_session = session

            try:
                while True:
                    if self._cancel_event.is_set() or self._pause_event.is_set():
                        latest_size, _ = self._read_local_file_size()
                        return self._finish_interrupted(
                            latest_size if latest_size is not None else initial_size,
                            total_bytes,
                        )

                    current_size, size_error = self._read_local_file_size()
                    if current_size is None:
                        return self._finish_error(
                            size_error or MSG_FILE_NOT_FOUND,
                            initial_size,
                            total_bytes,
                        )

                    self._set_state(DownloadState.CONNECTING)
                    self._emit_log(
                        LogLevel.INFO,
                        MSG_CONNECTING.format(current_size=format_bytes(current_size)),
                    )

                    headers = {
                        HEADER_RANGE: RANGE_HEADER_TEMPLATE.format(start=current_size),
                        HEADER_USER_AGENT: DEFAULT_USER_AGENT,
                        HEADER_ACCEPT_ENCODING: ACCEPT_ENCODING_IDENTITY,
                    }

                    bytes_written_this_attempt = ZERO_BYTES
                    downloaded_bytes = current_size

                    try:
                        with session.get(
                            self._url,
                            headers=headers,
                            stream=True,
                            timeout=(self._connect_timeout, self._read_timeout),
                            allow_redirects=True,
                        ) as response:
                            with self._state_lock:
                                self._active_response = response

                            try:
                                if self._cancel_event.is_set() or self._pause_event.is_set():
                                    return self._finish_interrupted(current_size, total_bytes)

                                status_code = response.status_code

                                if status_code == HTTP_OK:
                                    return self._finish_error(
                                        MSG_RESUME_UNSUPPORTED_200,
                                        current_size,
                                        total_bytes,
                                        supports_resume=False,
                                        state=DownloadState.RESUME_UNSUPPORTED,
                                        log_level=LogLevel.WARNING,
                                    )

                                if status_code == HTTP_RANGE_NOT_SATISFIABLE:
                                    return self._handle_416_response(
                                        current_size,
                                        response.headers.get(HEADER_CONTENT_RANGE),
                                    )

                                if status_code in NON_RETRYABLE_EXPIRED_STATUS_CODES:
                                    return self._finish_error(
                                        MSG_EXPIRED_OR_ACCESS_DENIED.format(
                                            status_code=status_code
                                        ),
                                        current_size,
                                        total_bytes,
                                    )

                                if status_code != HTTP_PARTIAL_CONTENT:
                                    is_retryable_status = (
                                        status_code in RETRYABLE_STATUS_CODES
                                        or (
                                            HTTP_SERVER_ERROR_MIN
                                            <= status_code
                                            <= HTTP_SERVER_ERROR_MAX
                                        )
                                    )
                                    if is_retryable_status:
                                        attempt += 1
                                        reason = MSG_SERVER_ERROR_RETRYABLE.format(
                                            status_code=status_code
                                        )
                                        retry_result = self._wait_for_retry(
                                            attempt, reason, current_size, total_bytes
                                        )
                                        if retry_result is not None:
                                            return retry_result
                                        continue

                                    return self._finish_error(
                                        MSG_UNEXPECTED_HTTP_STATUS.format(
                                            status_code=status_code
                                        ),
                                        current_size,
                                        total_bytes,
                                    )

                                # HTTP 206 Partial Content — validate Content-Range BEFORE opening file
                                raw_content_range = response.headers.get(HEADER_CONTENT_RANGE)
                                range_info = parse_content_range(raw_content_range)
                                if (
                                    range_info is None
                                    or range_info.is_unsatisfied
                                    or range_info.start is None
                                    or range_info.end is None
                                ):
                                    return self._finish_error(
                                        MSG_INVALID_CONTENT_RANGE.format(
                                            header=raw_content_range or ""
                                        ),
                                        current_size,
                                        total_bytes,
                                        supports_resume=False,
                                    )

                                if range_info.start != current_size:
                                    return self._finish_error(
                                        MSG_MISMATCHED_CONTENT_RANGE.format(
                                            server_start=range_info.start,
                                            local_size=current_size,
                                        ),
                                        current_size,
                                        range_info.total,
                                        supports_resume=False,
                                    )

                                expected_end_exclusive = range_info.end + 1
                                total_bytes = self._resolve_total_bytes(
                                    current_size,
                                    range_info,
                                    response.headers.get(HEADER_CONTENT_LENGTH),
                                )
                                upper_bound = (
                                    min(expected_end_exclusive, total_bytes)
                                    if total_bytes is not None
                                    else expected_end_exclusive
                                )

                                # Disk space safety check before writing any data
                                if total_bytes is not None:
                                    remaining_bytes = max(ZERO_BYTES, total_bytes - current_size)
                                    required_space = remaining_bytes + MIN_FREE_SPACE_BUFFER_BYTES
                                    free_space = get_free_disk_space(self._file_path)
                                    if free_space is not None and free_space < required_space:
                                        return self._finish_error(
                                            MSG_INSUFFICIENT_DISK_SPACE.format(
                                                required_space=format_bytes(required_space),
                                                free_space=format_bytes(free_space),
                                            ),
                                            current_size,
                                            total_bytes,
                                        )

                                self._set_state(DownloadState.DOWNLOADING)
                                if total_bytes is not None:
                                    self._emit_log(
                                        LogLevel.INFO,
                                        MSG_DOWNLOAD_STARTED_KNOWN_TOTAL.format(
                                            current_size=format_bytes(current_size),
                                            total_size=format_bytes(total_bytes),
                                        ),
                                    )
                                else:
                                    self._emit_log(
                                        LogLevel.INFO,
                                        MSG_DOWNLOAD_STARTED_UNKNOWN_TOTAL.format(
                                            current_size=format_bytes(current_size),
                                        ),
                                    )

                                self._emit_progress(
                                    downloaded_bytes,
                                    total_bytes,
                                    ema_speed,
                                    DownloadState.DOWNLOADING,
                                )

                                bytes_since_flush = ZERO_BYTES
                                bytes_since_progress = ZERO_BYTES
                                last_progress_time = time.monotonic()

                                with open(self._file_path, FILE_MODE_APPEND_BINARY) as file_handle:
                                    synced = False
                                    try:
                                        for chunk in response.iter_content(
                                            chunk_size=self._chunk_size
                                        ):
                                            if (
                                                self._cancel_event.is_set()
                                                or self._pause_event.is_set()
                                            ):
                                                self._safe_flush_and_sync(file_handle)
                                                synced = True
                                                return self._finish_interrupted(
                                                    downloaded_bytes, total_bytes
                                                )

                                            if not chunk:
                                                continue

                                            chunk_len = len(chunk)
                                            if downloaded_bytes + chunk_len > upper_bound:
                                                self._safe_flush_and_sync(file_handle)
                                                synced = True
                                                return self._finish_error(
                                                    MSG_RESPONSE_EXCEEDED_RANGE.format(
                                                        expected_limit=format_bytes(upper_bound),
                                                        received_total=format_bytes(
                                                            downloaded_bytes + chunk_len
                                                        ),
                                                    ),
                                                    downloaded_bytes,
                                                    total_bytes,
                                                    supports_resume=False,
                                                )

                                            file_handle.write(chunk)
                                            downloaded_bytes += chunk_len
                                            bytes_written_this_attempt += chunk_len
                                            bytes_since_flush += chunk_len
                                            bytes_since_progress += chunk_len

                                            if bytes_since_flush >= FLUSH_INTERVAL_BYTES:
                                                file_handle.flush()
                                                bytes_since_flush = ZERO_BYTES

                                            if (
                                                self._cancel_event.is_set()
                                                or self._pause_event.is_set()
                                            ):
                                                self._safe_flush_and_sync(file_handle)
                                                synced = True
                                                return self._finish_interrupted(
                                                    downloaded_bytes, total_bytes
                                                )

                                            now = time.monotonic()
                                            elapsed = now - last_progress_time
                                            if elapsed >= PROGRESS_UPDATE_INTERVAL_SECONDS:
                                                instant_speed = bytes_since_progress / elapsed
                                                if ema_speed <= ZERO_SPEED:
                                                    ema_speed = instant_speed
                                                else:
                                                    ema_speed = (
                                                        SPEED_SMOOTHING_ALPHA * instant_speed
                                                        + (1.0 - SPEED_SMOOTHING_ALPHA) * ema_speed
                                                    )
                                                self._emit_progress(
                                                    downloaded_bytes,
                                                    total_bytes,
                                                    ema_speed,
                                                    DownloadState.DOWNLOADING,
                                                )
                                                last_progress_time = now
                                                bytes_since_progress = ZERO_BYTES

                                        # Strict flush & fsync on natural stream end: let OSError propagate
                                        synced = True
                                        file_handle.flush()
                                        os.fsync(file_handle.fileno())
                                    finally:
                                        if not synced:
                                            self._safe_flush_and_sync(file_handle)
                            finally:
                                with self._state_lock:
                                    self._active_response = None

                        if self._cancel_event.is_set() or self._pause_event.is_set():
                            return self._finish_interrupted(downloaded_bytes, total_bytes)

                        # Stream closed cleanly — verify full declared range/total was received
                        if downloaded_bytes < expected_end_exclusive or (
                            total_bytes is not None and downloaded_bytes < total_bytes
                        ):
                            if bytes_written_this_attempt > ZERO_BYTES:
                                attempt = 0
                            attempt += 1
                            expected_display = (
                                total_bytes
                                if total_bytes is not None
                                else expected_end_exclusive
                            )
                            reason = MSG_PREMATURE_EOF.format(
                                downloaded_size=format_bytes(downloaded_bytes),
                                total_size=format_bytes(expected_display),
                            )
                            retry_result = self._wait_for_retry(
                                attempt, reason, downloaded_bytes, total_bytes
                            )
                            if retry_result is not None:
                                return retry_result
                            continue

                        final_total = total_bytes if total_bytes is not None else downloaded_bytes
                        return self._finish_completed(
                            downloaded_bytes,
                            final_total,
                            MSG_DOWNLOAD_COMPLETED.format(total_size=format_bytes(final_total)),
                        )

                    except requests.exceptions.RequestException as exc:
                        if self._cancel_event.is_set() or self._pause_event.is_set():
                            return self._finish_interrupted(downloaded_bytes, total_bytes)

                        if bytes_written_this_attempt > ZERO_BYTES:
                            attempt = 0
                        attempt += 1
                        reason = MSG_NETWORK_ERROR.format(error=str(exc))
                        retry_result = self._wait_for_retry(
                            attempt, reason, downloaded_bytes, total_bytes
                        )
                        if retry_result is not None:
                            return retry_result
                        continue

                    except OSError as exc:
                        if self._cancel_event.is_set() or self._pause_event.is_set():
                            return self._finish_interrupted(downloaded_bytes, total_bytes)

                        if self._is_non_retryable_os_error(exc):
                            return self._finish_error(
                                MSG_DISK_OR_PERMISSION_ERROR.format(error=str(exc)),
                                downloaded_bytes,
                                total_bytes,
                            )

                        if bytes_written_this_attempt > ZERO_BYTES:
                            attempt = 0
                        attempt += 1
                        reason = MSG_NETWORK_ERROR.format(error=str(exc))
                        retry_result = self._wait_for_retry(
                            attempt, reason, downloaded_bytes, total_bytes
                        )
                        if retry_result is not None:
                            return retry_result
                        continue
            finally:
                with self._state_lock:
                    self._active_response = None
                    self._active_session = None
