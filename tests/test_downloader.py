"""Comprehensive end-to-end and unit tests for the ResumeFlow download engine."""

from __future__ import annotations

import hashlib
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Callable, Optional

import pytest

from src.constants import (
    ACCEPT_ENCODING_IDENTITY,
    DownloadState,
    HEADER_ACCEPT_ENCODING,
    HEADER_CONTENT_LENGTH,
    HEADER_CONTENT_RANGE,
    HEADER_RANGE,
    HTTP_FORBIDDEN,
    HTTP_OK,
    HTTP_PARTIAL_CONTENT,
    HTTP_RANGE_NOT_SATISFIABLE,
    HTTP_TOO_MANY_REQUESTS,
)
from src.downloader import ResumableDownloader
from src.utils import (
    format_bytes,
    format_eta,
    format_speed,
    get_clean_target_path,
    has_partial_extension,
    parse_content_range,
    rename_completed_file,
    validate_url,
)

TEST_PAYLOAD_SIZE = 512 * 1024  # 512 KB deterministic payload
TEST_PARTIAL_SIZE = 128 * 1024  # 128 KB already downloaded
TEST_CHUNK_SIZE = 16 * 1024  # 16 KB chunks for fast, multi-chunk tests
TEST_RETRY_DELAY = 0.05  # Fast retries in tests


def _make_deterministic_payload(size: int) -> bytes:
    """Generate deterministic pseudo-random bytes for SHA-256 verification."""
    block = hashlib.sha256(b"ResumeFlow-Test-Seed").digest()
    repeats = (size // len(block)) + 1
    return (block * repeats)[:size]


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(65536):
            digest.update(chunk)
    return digest.hexdigest()


class _LocalTestServer:
    """Context-managed local HTTP server with customizable GET handler."""

    def __init__(self, handler_fn: Callable[[BaseHTTPRequestHandler], None]) -> None:
        self._handler_fn = handler_fn
        self.requests_seen: list[dict[str, Optional[str]]] = []
        server_ref = self

        class _Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:  # noqa: N802
                server_ref.requests_seen.append(
                    {
                        "path": self.path,
                        HEADER_RANGE: self.headers.get(HEADER_RANGE),
                        HEADER_ACCEPT_ENCODING: self.headers.get(HEADER_ACCEPT_ENCODING),
                    }
                )
                server_ref._handler_fn(self)

            def log_message(self, format: str, *args: object) -> None:  # noqa: A002
                return

        self._httpd = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)

    @property
    def url(self) -> str:
        host, port = self._httpd.server_address
        return f"http://{host}:{port}/file.bin"

    def __enter__(self) -> _LocalTestServer:
        self._thread.start()
        return self

    def __exit__(self, *args: object) -> None:
        self._httpd.shutdown()
        self._httpd.server_close()
        self._thread.join(timeout=2.0)


def _parse_range_start(header: Optional[str]) -> int:
    assert header is not None and header.startswith("bytes=")
    start_str = header.removeprefix("bytes=").split("-", 1)[0]
    return int(start_str)


def test_resume_206_partial_content_completes_byte_exact(tmp_path: Path) -> None:
    payload = _make_deterministic_payload(TEST_PAYLOAD_SIZE)
    expected_hash = hashlib.sha256(payload).hexdigest()

    partial_file = tmp_path / "archive.iso.crdownload"
    partial_file.write_bytes(payload[:TEST_PARTIAL_SIZE])

    def handler(req: BaseHTTPRequestHandler) -> None:
        start = _parse_range_start(req.headers.get(HEADER_RANGE))
        remaining = payload[start:]
        req.send_response(HTTP_PARTIAL_CONTENT)
        req.send_header(
            HEADER_CONTENT_RANGE,
            f"bytes {start}-{len(payload) - 1}/{len(payload)}",
        )
        req.send_header(HEADER_CONTENT_LENGTH, str(len(remaining)))
        req.end_headers()
        req.wfile.write(remaining)

    with _LocalTestServer(handler) as server:
        downloader = ResumableDownloader(
            file_path=str(partial_file),
            url=server.url,
            chunk_size=TEST_CHUNK_SIZE,
            retry_base_delay=TEST_RETRY_DELAY,
        )
        result = downloader.run()

    assert result.state == DownloadState.COMPLETED
    assert result.downloaded_bytes == TEST_PAYLOAD_SIZE
    assert result.total_bytes == TEST_PAYLOAD_SIZE
    assert _sha256_file(partial_file) == expected_hash
    assert server.requests_seen[0][HEADER_RANGE] == f"bytes={TEST_PARTIAL_SIZE}-"
    assert server.requests_seen[0][HEADER_ACCEPT_ENCODING] == ACCEPT_ENCODING_IDENTITY


def test_200_ok_aborts_without_modifying_existing_file(tmp_path: Path) -> None:
    original_bytes = b"IMPORTANT_EXISTING_PARTIAL_DATA_1234567890"
    partial_file = tmp_path / "video.mkv.crdownload"
    partial_file.write_bytes(original_bytes)

    def handler(req: BaseHTTPRequestHandler) -> None:
        body = b"COMPLETELY_DIFFERENT_FULL_FILE_CONTENT"
        req.send_response(HTTP_OK)
        req.send_header(HEADER_CONTENT_LENGTH, str(len(body)))
        req.end_headers()
        req.wfile.write(body)

    with _LocalTestServer(handler) as server:
        downloader = ResumableDownloader(
            file_path=str(partial_file),
            url=server.url,
            chunk_size=TEST_CHUNK_SIZE,
            retry_base_delay=TEST_RETRY_DELAY,
        )
        result = downloader.run()

    assert result.state == DownloadState.RESUME_UNSUPPORTED
    assert result.supports_resume is False
    assert partial_file.read_bytes() == original_bytes


def test_mismatched_content_range_aborts_without_corrupting_file(tmp_path: Path) -> None:
    original_bytes = b"A" * 4096
    partial_file = tmp_path / "data.bin.crdownload"
    partial_file.write_bytes(original_bytes)

    def handler(req: BaseHTTPRequestHandler) -> None:
        body = b"B" * 4096
        req.send_response(HTTP_PARTIAL_CONTENT)
        # Wrong start offset (0 instead of 4096)
        req.send_header(HEADER_CONTENT_RANGE, f"bytes 0-{len(body) - 1}/8192")
        req.send_header(HEADER_CONTENT_LENGTH, str(len(body)))
        req.end_headers()
        req.wfile.write(body)

    with _LocalTestServer(handler) as server:
        downloader = ResumableDownloader(
            file_path=str(partial_file),
            url=server.url,
            chunk_size=TEST_CHUNK_SIZE,
            retry_base_delay=TEST_RETRY_DELAY,
        )
        result = downloader.run()

    assert result.state == DownloadState.ERROR
    assert partial_file.read_bytes() == original_bytes


def test_oversized_response_aborts_before_writing_excess_bytes(tmp_path: Path) -> None:
    original_bytes = b"X" * 1024
    partial_file = tmp_path / "oversized.bin.crdownload"
    partial_file.write_bytes(original_bytes)

    def handler(req: BaseHTTPRequestHandler) -> None:
        req.send_response(HTTP_PARTIAL_CONTENT)
        # Server claims 100 bytes (1024..1123), but sends 500 bytes
        req.send_header(HEADER_CONTENT_RANGE, "bytes 1024-1123/1124")
        req.send_header(HEADER_CONTENT_LENGTH, "500")
        req.end_headers()
        req.wfile.write(b"Y" * 500)

    with _LocalTestServer(handler) as server:
        downloader = ResumableDownloader(
            file_path=str(partial_file),
            url=server.url,
            chunk_size=500,
            retry_base_delay=TEST_RETRY_DELAY,
        )
        result = downloader.run()

    assert result.state == DownloadState.ERROR
    assert partial_file.read_bytes() == original_bytes


def test_mid_stream_disconnect_retries_from_updated_disk_size(tmp_path: Path) -> None:
    payload = _make_deterministic_payload(TEST_PAYLOAD_SIZE)
    expected_hash = hashlib.sha256(payload).hexdigest()

    partial_file = tmp_path / "large.zip.crdownload"
    partial_file.write_bytes(payload[:TEST_PARTIAL_SIZE])

    call_count = 0

    def handler(req: BaseHTTPRequestHandler) -> None:
        nonlocal call_count
        call_count += 1
        start = _parse_range_start(req.headers.get(HEADER_RANGE))
        remaining = payload[start:]
        req.send_response(HTTP_PARTIAL_CONTENT)
        req.send_header(
            HEADER_CONTENT_RANGE,
            f"bytes {start}-{len(payload) - 1}/{len(payload)}",
        )
        req.send_header(HEADER_CONTENT_LENGTH, str(len(remaining)))
        req.end_headers()
        if call_count == 1:
            # Send only 100 KB and drop the connection mid-stream
            req.wfile.write(remaining[: 100 * 1024])
            req.wfile.flush()
            return
        req.wfile.write(remaining)

    with _LocalTestServer(handler) as server:
        downloader = ResumableDownloader(
            file_path=str(partial_file),
            url=server.url,
            chunk_size=TEST_CHUNK_SIZE,
            retry_base_delay=TEST_RETRY_DELAY,
        )
        result = downloader.run()

    assert result.state == DownloadState.COMPLETED
    assert call_count == 2
    # Second request must start from the exact updated disk offset (> initial partial size)
    second_start = _parse_range_start(server.requests_seen[1][HEADER_RANGE])
    assert TEST_PARTIAL_SIZE < second_start <= TEST_PARTIAL_SIZE + 100 * 1024
    assert _sha256_file(partial_file) == expected_hash


def test_416_already_complete_returns_completed(tmp_path: Path) -> None:
    partial_file = tmp_path / "done.bin.crdownload"
    partial_file.write_bytes(b"0" * 2048)

    def handler(req: BaseHTTPRequestHandler) -> None:
        req.send_response(HTTP_RANGE_NOT_SATISFIABLE)
        req.send_header(HEADER_CONTENT_RANGE, "bytes */2048")
        req.end_headers()

    with _LocalTestServer(handler) as server:
        downloader = ResumableDownloader(
            file_path=str(partial_file),
            url=server.url,
            retry_base_delay=TEST_RETRY_DELAY,
        )
        result = downloader.run()

    assert result.state == DownloadState.COMPLETED
    assert result.downloaded_bytes == 2048
    assert result.total_bytes == 2048


def test_416_local_larger_than_remote_returns_error(tmp_path: Path) -> None:
    partial_file = tmp_path / "too_big.bin.crdownload"
    partial_file.write_bytes(b"0" * 4096)

    def handler(req: BaseHTTPRequestHandler) -> None:
        req.send_response(HTTP_RANGE_NOT_SATISFIABLE)
        req.send_header(HEADER_CONTENT_RANGE, "bytes */2048")
        req.end_headers()

    with _LocalTestServer(handler) as server:
        downloader = ResumableDownloader(
            file_path=str(partial_file),
            url=server.url,
            retry_base_delay=TEST_RETRY_DELAY,
        )
        result = downloader.run()

    assert result.state == DownloadState.ERROR


def test_403_expired_link_does_not_retry(tmp_path: Path) -> None:
    partial_file = tmp_path / "expired.bin.crdownload"
    partial_file.write_bytes(b"1234")

    def handler(req: BaseHTTPRequestHandler) -> None:
        req.send_response(HTTP_FORBIDDEN)
        req.end_headers()

    with _LocalTestServer(handler) as server:
        downloader = ResumableDownloader(
            file_path=str(partial_file),
            url=server.url,
            max_retries=3,
            retry_base_delay=TEST_RETRY_DELAY,
        )
        result = downloader.run()

    assert result.state == DownloadState.ERROR
    assert len(server.requests_seen) == 1


def test_429_transient_status_retries_and_succeeds(tmp_path: Path) -> None:
    payload = _make_deterministic_payload(64 * 1024)
    partial_file = tmp_path / "throttled.bin.crdownload"
    partial_file.write_bytes(payload[: 16 * 1024])
    attempts = 0

    def handler(req: BaseHTTPRequestHandler) -> None:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            req.send_response(HTTP_TOO_MANY_REQUESTS)
            req.end_headers()
            return
        start = _parse_range_start(req.headers.get(HEADER_RANGE))
        remaining = payload[start:]
        req.send_response(HTTP_PARTIAL_CONTENT)
        req.send_header(
            HEADER_CONTENT_RANGE,
            f"bytes {start}-{len(payload) - 1}/{len(payload)}",
        )
        req.send_header(HEADER_CONTENT_LENGTH, str(len(remaining)))
        req.end_headers()
        req.wfile.write(remaining)

    with _LocalTestServer(handler) as server:
        downloader = ResumableDownloader(
            file_path=str(partial_file),
            url=server.url,
            chunk_size=TEST_CHUNK_SIZE,
            retry_base_delay=TEST_RETRY_DELAY,
        )
        result = downloader.run()

    assert result.state == DownloadState.COMPLETED
    assert attempts == 2
    assert partial_file.read_bytes() == payload


def test_pause_and_subsequent_resume_completes_byte_exact(tmp_path: Path) -> None:
    payload = _make_deterministic_payload(TEST_PAYLOAD_SIZE)
    expected_hash = hashlib.sha256(payload).hexdigest()

    partial_file = tmp_path / "pausable.iso.crdownload"
    partial_file.write_bytes(payload[:TEST_PARTIAL_SIZE])

    def handler(req: BaseHTTPRequestHandler) -> None:
        start = _parse_range_start(req.headers.get(HEADER_RANGE))
        remaining = payload[start:]
        req.send_response(HTTP_PARTIAL_CONTENT)
        req.send_header(
            HEADER_CONTENT_RANGE,
            f"bytes {start}-{len(payload) - 1}/{len(payload)}",
        )
        req.send_header(HEADER_CONTENT_LENGTH, str(len(remaining)))
        req.end_headers()
        # Stream slowly in small slices so pause triggers mid-download
        offset = 0
        slice_size = 16 * 1024
        while offset < len(remaining):
            try:
                req.wfile.write(remaining[offset : offset + slice_size])
                req.wfile.flush()
            except OSError:
                break
            offset += slice_size
            time.sleep(0.01)

    with _LocalTestServer(handler) as server:
        first_run = ResumableDownloader(
            file_path=str(partial_file),
            url=server.url,
            chunk_size=TEST_CHUNK_SIZE,
            retry_base_delay=TEST_RETRY_DELAY,
        )

        def trigger_pause() -> None:
            time.sleep(0.06)
            first_run.pause()

        pauser = threading.Thread(target=trigger_pause, daemon=True)
        pauser.start()
        paused_result = first_run.run()
        pauser.join(timeout=2.0)

        assert paused_result.state == DownloadState.PAUSED
        paused_size = os.path.getsize(partial_file)
        assert TEST_PARTIAL_SIZE <= paused_size < TEST_PAYLOAD_SIZE

        # Resume from paused state
        second_run = ResumableDownloader(
            file_path=str(partial_file),
            url=server.url,
            chunk_size=TEST_CHUNK_SIZE,
            retry_base_delay=TEST_RETRY_DELAY,
        )
        final_result = second_run.run()

    assert final_result.state == DownloadState.COMPLETED
    assert _sha256_file(partial_file) == expected_hash


def test_partial_extension_rename_and_collision_safety(tmp_path: Path) -> None:
    existing = tmp_path / "movie.mp4"
    existing.write_bytes(b"existing-file")

    downloaded = tmp_path / "movie.mp4.crdownload"
    downloaded.write_bytes(b"new-download")

    assert has_partial_extension(str(downloaded)) is True
    assert has_partial_extension(str(existing)) is False

    target = get_clean_target_path(str(downloaded))
    assert target.endswith("movie (1).mp4")

    ok, new_path, _ = rename_completed_file(str(downloaded))
    assert ok is True
    assert Path(new_path).read_bytes() == b"new-download"
    assert existing.read_bytes() == b"existing-file"

    # Dot-only partial filename guard
    dot_only = tmp_path / ".crdownload"
    assert get_clean_target_path(str(dot_only)) == str(dot_only)


def test_utils_formatting_and_validation() -> None:
    assert format_bytes(0) == "0 B"
    assert format_bytes(1024 * 1024) == "1.00 MB"
    assert format_speed(5.5 * 1024 * 1024) == "5.50 MB/s"
    assert format_eta(None) == "--"
    assert format_eta(65) == "1 dk 5 sn"

    valid, _ = validate_url("https://example.com/bigfile.iso")
    assert valid is True
    valid_ftp, _ = validate_url("ftp://example.com/bigfile.iso")
    assert valid_ftp is False

    parsed = parse_content_range("bytes 100-199/500")
    assert parsed is not None
    assert parsed.start == 100
    assert parsed.end == 199
    assert parsed.total == 500
    assert parsed.is_unsatisfied is False

    unsatisfied = parse_content_range("bytes */500")
    assert unsatisfied is not None
    assert unsatisfied.is_unsatisfied is True
    assert unsatisfied.total == 500
