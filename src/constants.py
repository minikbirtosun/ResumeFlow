"""Centralized constants, enumerations, and message templates for ResumeFlow."""

from __future__ import annotations

import errno
from enum import Enum
from typing import Final


class DownloadState(str, Enum):
    """Lifecycle states of a resumable download."""

    IDLE = "IDLE"
    CONNECTING = "CONNECTING"
    DOWNLOADING = "DOWNLOADING"
    PAUSED = "PAUSED"
    RETRYING = "RETRYING"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    ERROR = "ERROR"
    RESUME_UNSUPPORTED = "RESUME_UNSUPPORTED"


class LogLevel(str, Enum):
    """Severity levels for structured download engine log events."""

    INFO = "INFO"
    SUCCESS = "SUCCESS"
    WARNING = "WARNING"
    ERROR = "ERROR"


# Application metadata
APP_NAME: Final[str] = "ResumeFlow"
APP_VERSION: Final[str] = "1.0.0"

# HTTP status codes
HTTP_OK: Final[int] = 200
HTTP_PARTIAL_CONTENT: Final[int] = 206
HTTP_UNAUTHORIZED: Final[int] = 401
HTTP_FORBIDDEN: Final[int] = 403
HTTP_NOT_FOUND: Final[int] = 404
HTTP_REQUEST_TIMEOUT: Final[int] = 408
HTTP_GONE: Final[int] = 410
HTTP_RANGE_NOT_SATISFIABLE: Final[int] = 416
HTTP_TOO_MANY_REQUESTS: Final[int] = 429
HTTP_SERVER_ERROR_MIN: Final[int] = 500
HTTP_SERVER_ERROR_MAX: Final[int] = 599

RETRYABLE_STATUS_CODES: Final[frozenset[int]] = frozenset(
    {
        HTTP_REQUEST_TIMEOUT,
        HTTP_TOO_MANY_REQUESTS,
    }
)

NON_RETRYABLE_EXPIRED_STATUS_CODES: Final[frozenset[int]] = frozenset(
    {
        HTTP_UNAUTHORIZED,
        HTTP_FORBIDDEN,
        HTTP_NOT_FOUND,
        HTTP_GONE,
    }
)

# Non-retryable filesystem/OS error numbers
NON_RETRYABLE_OS_ERRNOS: Final[frozenset[int]] = frozenset(
    {
        errno.ENOSPC,
        errno.EIO,
        errno.EACCES,
        errno.EPERM,
        errno.EROFS,
        errno.ENOENT,
        errno.EISDIR,
        errno.ENAMETOOLONG,
        errno.EBADF,
    }
)

# HTTP header names and values
HEADER_RANGE: Final[str] = "Range"
HEADER_CONTENT_RANGE: Final[str] = "Content-Range"
HEADER_CONTENT_LENGTH: Final[str] = "Content-Length"
HEADER_ACCEPT_ENCODING: Final[str] = "Accept-Encoding"
HEADER_USER_AGENT: Final[str] = "User-Agent"

ACCEPT_ENCODING_IDENTITY: Final[str] = "identity"

DEFAULT_USER_AGENT: Final[str] = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)

RANGE_HEADER_TEMPLATE: Final[str] = "bytes={start}-"
CONTENT_RANGE_RANGE_PATTERN: Final[str] = r"^\s*bytes\s+(\d+)-(\d+)/(\d+|\*)\s*$"
CONTENT_RANGE_UNSATISFIED_PATTERN: Final[str] = r"^\s*bytes\s+\*/(\d+|\*)\s*$"
CONTENT_RANGE_UNKNOWN_MARKER: Final[str] = "*"

# Engine tuning parameters
CHUNK_SIZE_BYTES: Final[int] = 1024 * 1024  # 1 MB
CONNECT_TIMEOUT_SECONDS: Final[int] = 15
READ_TIMEOUT_SECONDS: Final[int] = 30
MAX_RETRIES: Final[int] = 5
RETRY_BASE_DELAY_SECONDS: Final[float] = 2.0
RETRY_MAX_DELAY_SECONDS: Final[float] = 30.0
RETRY_POLL_INTERVAL_SECONDS: Final[float] = 0.1
PROGRESS_UPDATE_INTERVAL_SECONDS: Final[float] = 0.25
FLUSH_INTERVAL_BYTES: Final[int] = 16 * 1024 * 1024  # 16 MB
SPEED_SMOOTHING_ALPHA: Final[float] = 0.3
MIN_FREE_SPACE_BUFFER_BYTES: Final[int] = 50 * 1024 * 1024  # 50 MB

# Numeric & file operation constants
FILE_MODE_APPEND_BINARY: Final[str] = "ab"
ZERO_BYTES: Final[int] = 0
ZERO_SPEED: Final[float] = 0.0
PERCENTAGE_MIN: Final[float] = 0.0
PERCENTAGE_MAX: Final[float] = 100.0
BACKOFF_EXPONENT_BASE: Final[int] = 2

# File extensions and naming
PARTIAL_EXTENSIONS: Final[tuple[str, ...]] = (
    ".crdownload",
    ".part",
    ".download",
    ".partial",
)
DUPLICATE_FILENAME_TEMPLATE: Final[str] = "{stem} ({index}){suffix}"
DUPLICATE_START_INDEX: Final[int] = 1

# URL validation
ALLOWED_URL_SCHEMES: Final[tuple[str, ...]] = ("http", "https")

# Formatting constants
BYTES_PER_UNIT: Final[float] = 1024.0
SIZE_UNITS: Final[tuple[str, ...]] = ("B", "KB", "MB", "GB", "TB")
SECONDS_PER_MINUTE: Final[int] = 60
SECONDS_PER_HOUR: Final[int] = 3600
SECONDS_PER_DAY: Final[int] = 86400
ETA_UNKNOWN_TEXT: Final[str] = "--"
SPEED_SUFFIX: Final[str] = "/s"
TIME_UNIT_DAY: Final[str] = "gün"
TIME_UNIT_HOUR: Final[str] = "sa"
TIME_UNIT_MINUTE: Final[str] = "dk"
TIME_UNIT_SECOND: Final[str] = "sn"

# Validation messages (Turkish)
MSG_URL_EMPTY: Final[str] = "İndirme bağlantısı (URL) boş olamaz."
MSG_URL_WHITESPACE: Final[str] = "İndirme bağlantısı boşluk karakteri içeremez."
MSG_URL_INVALID_SCHEME: Final[str] = (
    "Geçersiz bağlantı protokolü. Yalnızca HTTP veya HTTPS bağlantıları desteklenir."
)
MSG_URL_INVALID_HOST: Final[str] = "Bağlantı geçerli bir sunucu adresi (domain) içermiyor."

# File rename messages (Turkish)
MSG_RENAME_FILE_NOT_FOUND: Final[str] = "Yeniden adlandırılacak dosya bulunamadı."
MSG_RENAME_NOT_NEEDED: Final[str] = "Dosyada geçici indirme uzantısı bulunmuyor."
MSG_RENAME_SUCCESS: Final[str] = "Dosya adı temizlendi: {new_name}"
MSG_RENAME_FAILED: Final[str] = "Dosya yeniden adlandırılamadı: {error}"

# Engine log & result messages (Turkish)
MSG_FILE_NOT_FOUND: Final[str] = "Seçilen dosya diskte bulunamadı."
MSG_FILE_IS_DIRECTORY: Final[str] = "Seçilen yol bir klasördür, lütfen yarım kalan bir dosya seçin."
MSG_FILE_READ_SIZE_ERROR: Final[str] = "Dosya boyutu okunamadı: {error}"
MSG_CONNECTING: Final[str] = "Sunucuya bağlanılıyor (Mevcut boyut: {current_size})..."
MSG_RESUME_UNSUPPORTED_200: Final[str] = (
    "Sunucu kaldığı yerden devam etmeyi (HTTP 206) desteklemiyor ve dosyanın tamamını "
    "(HTTP 200 OK) göndermeye çalıştı. Mevcut dosyanızın bozulmaması için işlem durduruldu."
)
MSG_INVALID_CONTENT_RANGE: Final[str] = (
    "Sunucu geçersiz veya eksik Content-Range başlığı döndürdü ({header}). "
    "Dosya bütünlüğünü korumak için işlem durduruldu."
)
MSG_MISMATCHED_CONTENT_RANGE: Final[str] = (
    "Sunucunun döndürdüğü başlangıç baytı ({server_start}) mevcut dosya boyutuyla "
    "({local_size}) eşleşmiyor. Dosya bozulmasını önlemek için işlem durduruldu."
)
MSG_RESPONSE_EXCEEDED_RANGE: Final[str] = (
    "Sunucu Content-Range başlığında belirtilen boyuttan daha fazla veri gönderdi "
    "(Beklenen sınır: {expected_limit}, Gelen: {received_total}). "
    "Dosya bozulmasını önlemek için işlem durduruldu."
)
MSG_ALREADY_COMPLETED_416: Final[str] = (
    "Dosya zaten %100 tamamlanmış ({total_size}). Ek indirme gerekmiyor."
)
MSG_LOCAL_LARGER_THAN_REMOTE_416: Final[str] = (
    "Yerel dosya boyutu ({local_size}) sunucudaki dosya boyutundan ({remote_size}) büyük. "
    "Yanlış dosya veya bağlantı seçilmiş olabilir."
)
MSG_RANGE_NOT_SATISFIABLE_416: Final[str] = (
    "Sunucu istenen bayt aralığını karşılayamadı (HTTP 416). Bağlantı veya dosya uyumsuz olabilir."
)
MSG_EXPIRED_OR_ACCESS_DENIED: Final[str] = (
    "Bağlantının süresi dolmuş veya erişim reddedildi (HTTP {status_code}). "
    "Lütfen tarayıcıdan taze bir indirme bağlantısı kopyalayıp tekrar deneyin."
)
MSG_UNEXPECTED_HTTP_STATUS: Final[str] = (
    "Sunucudan beklenmeyen bir yanıt alındı (HTTP {status_code})."
)
MSG_SERVER_ERROR_RETRYABLE: Final[str] = (
    "Sunucu geçici bir hata döndürdü (HTTP {status_code})."
)
MSG_INSUFFICIENT_DISK_SPACE: Final[str] = (
    "Yetersiz disk alanı! Gereken: {required_space}, Kullanılabilir: {free_space}."
)
MSG_DOWNLOAD_STARTED_KNOWN_TOTAL: Final[str] = (
    "Kaldığı yerden devam ediliyor: {current_size} / {total_size}"
)
MSG_DOWNLOAD_STARTED_UNKNOWN_TOTAL: Final[str] = (
    "Kaldığı yerden devam ediliyor (Başlangıç: {current_size}, toplam boyut bilinmiyor)."
)
MSG_DOWNLOAD_PAUSED: Final[str] = "İndirme kullanıcı tarafından duraklatıldı ({downloaded_size})."
MSG_DOWNLOAD_CANCELLED: Final[str] = "İndirme kullanıcı tarafından iptal edildi."
MSG_DOWNLOAD_COMPLETED: Final[str] = "İndirme başarıyla tamamlandı! Toplam boyut: {total_size}."
MSG_PREMATURE_EOF: Final[str] = (
    "Bağlantı dosya tamamlanmadan kapandı ({downloaded_size} / {total_size})."
)
MSG_NETWORK_ERROR: Final[str] = "Ağ hatası oluştu: {error}"
MSG_DISK_OR_PERMISSION_ERROR: Final[str] = (
    "Disk veya dosya izin hatası nedeniyle indirme durduruldu: {error}"
)
MSG_RETRYING: Final[str] = (
    "{reason} {delay:.1f} saniye sonra yeniden denenecek (Deneme {attempt}/{max_retries})..."
)
MSG_MAX_RETRIES_EXCEEDED: Final[str] = (
    "Maksimum yeniden deneme sayısına ({max_retries}) ulaşıldı. Son hata: {reason}"
)
