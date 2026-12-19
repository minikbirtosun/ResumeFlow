"""Centralized UI theme palette, dimensions, typography, and Turkish text constants."""

from __future__ import annotations

from enum import Enum
from typing import Final

from src.constants import DownloadState, LogLevel


class UIEventType(str, Enum):
    """Thread-safe queue event types marshalled from the worker thread to the UI thread."""

    PROGRESS = "PROGRESS"
    LOG = "LOG"
    STATE = "STATE"
    FINISHED = "FINISHED"


# Appearance & theme mode
APPEARANCE_MODE: Final[str] = "dark"
DEFAULT_COLOR_THEME: Final[str] = "blue"

# Color palette — calm dark-slate eye-friendly design
COLOR_BG_MAIN: Final[str] = "#0F172A"
COLOR_BG_CARD: Final[str] = "#1E293B"
COLOR_BG_INPUT: Final[str] = "#0F172A"
COLOR_BG_METRIC: Final[str] = "#162032"
COLOR_BG_LOG: Final[str] = "#0B1120"

COLOR_BORDER: Final[str] = "#334155"
COLOR_BORDER_SUBTLE: Final[str] = "#263348"

COLOR_TEXT_PRIMARY: Final[str] = "#F1F5F9"
COLOR_TEXT_SECONDARY: Final[str] = "#94A3B8"
COLOR_TEXT_MUTED: Final[str] = "#64748B"
COLOR_TEXT_ON_ACCENT: Final[str] = "#FFFFFF"
COLOR_TEXT_ON_WARNING: Final[str] = "#0F172A"

COLOR_ACCENT: Final[str] = "#3B82F6"
COLOR_ACCENT_HOVER: Final[str] = "#2563EB"
COLOR_SECONDARY_BTN: Final[str] = "#334155"
COLOR_SECONDARY_BTN_HOVER: Final[str] = "#475569"

COLOR_SUCCESS: Final[str] = "#10B981"
COLOR_SUCCESS_BG: Final[str] = "#064E3B"
COLOR_WARNING: Final[str] = "#F59E0B"
COLOR_WARNING_HOVER: Final[str] = "#D97706"
COLOR_WARNING_BG: Final[str] = "#451A03"
COLOR_DANGER: Final[str] = "#EF4444"
COLOR_DANGER_HOVER: Final[str] = "#DC2626"
COLOR_DANGER_BG: Final[str] = "#450A0A"
COLOR_INFO: Final[str] = "#38BDF8"
COLOR_INFO_BG: Final[str] = "#0C4A6E"
COLOR_NEUTRAL_BADGE_BG: Final[str] = "#334155"

COLOR_PARTIAL_BADGE_BG: Final[str] = "#312E81"
COLOR_PARTIAL_BADGE_TEXT: Final[str] = "#C7D2FE"

COLOR_PROGRESS_TRACK: Final[str] = "#334155"
COLOR_PROGRESS_FILL: Final[str] = "#3B82F6"
COLOR_PROGRESS_COMPLETE: Final[str] = "#10B981"

# Typography
FONT_FAMILY: Final[str] = "Segoe UI"
FONT_FAMILY_MONO: Final[str] = "Consolas"
FONT_WEIGHT_BOLD: Final[str] = "bold"
FONT_WEIGHT_NORMAL: Final[str] = "normal"

FONT_SIZE_TITLE: Final[int] = 22
FONT_SIZE_SUBTITLE: Final[int] = 12
FONT_SIZE_SECTION: Final[int] = 13
FONT_SIZE_BODY: Final[int] = 13
FONT_SIZE_SMALL: Final[int] = 11
FONT_SIZE_METRIC_LABEL: Final[int] = 11
FONT_SIZE_METRIC_VALUE: Final[int] = 14
FONT_SIZE_PERCENT: Final[int] = 14
FONT_SIZE_BUTTON: Final[int] = 13
FONT_SIZE_LOG: Final[int] = 12
FONT_SIZE_BADGE: Final[int] = 11

# Window dimensions
WINDOW_WIDTH: Final[int] = 780
WINDOW_HEIGHT: Final[int] = 700
WINDOW_MIN_WIDTH: Final[int] = 680
WINDOW_MIN_HEIGHT: Final[int] = 620
WINDOW_GEOMETRY_TEMPLATE: Final[str] = "{width}x{height}"
WINDOW_TITLE_TEMPLATE: Final[str] = "{app_name} v{version}"

# Widget dimensions & radii
CARD_CORNER_RADIUS: Final[int] = 12
CARD_BORDER_WIDTH: Final[int] = 1
INPUT_CORNER_RADIUS: Final[int] = 8
INPUT_HEIGHT: Final[int] = 38
INPUT_BORDER_WIDTH: Final[int] = 1
BUTTON_CORNER_RADIUS: Final[int] = 8
BUTTON_HEIGHT: Final[int] = 38
ACTION_BUTTON_HEIGHT: Final[int] = 42
SMALL_BUTTON_HEIGHT: Final[int] = 26
SMALL_BUTTON_WIDTH: Final[int] = 74
SMALL_BUTTON_CORNER_RADIUS: Final[int] = 6
PICKER_BUTTON_WIDTH: Final[int] = 116
PASTE_BUTTON_WIDTH: Final[int] = 96
BADGE_CORNER_RADIUS: Final[int] = 12
PROGRESS_BAR_HEIGHT: Final[int] = 12
PROGRESS_BAR_CORNER_RADIUS: Final[int] = 6
METRIC_CORNER_RADIUS: Final[int] = 8
LOG_CORNER_RADIUS: Final[int] = 8
LOG_MIN_HEIGHT: Final[int] = 120
CHECKBOX_CORNER_RADIUS: Final[int] = 5
CHECKBOX_WIDTH: Final[int] = 18
CHECKBOX_HEIGHT: Final[int] = 18

# Spacing & padding
PAD_ZERO: Final[int] = 0
PAD_OUTER_X: Final[int] = 20
PAD_OUTER_Y: Final[int] = 16
PAD_CARD_X: Final[int] = 16
PAD_CARD_Y: Final[int] = 12
PAD_CARD_GAP: Final[int] = 10
PAD_INNER_XS: Final[int] = 4
PAD_INNER_SM: Final[int] = 6
PAD_INNER_MD: Final[int] = 10
PAD_INNER_LG: Final[int] = 14
BADGE_PAD_X: Final[int] = 12
BADGE_PAD_Y: Final[int] = 4

# Grid layout constants
GRID_WEIGHT_NONE: Final[int] = 0
GRID_WEIGHT_EXPAND: Final[int] = 1
GRID_UNIFORM_METRICS: Final[str] = "metrics"
GRID_UNIFORM_ACTIONS: Final[str] = "actions"
LOG_CARD_ROW_INDEX: Final[int] = 5
METRIC_COLUMN_COUNT: Final[int] = 3
ACTION_COLUMN_COUNT: Final[int] = 3

# Threading, polling & Tk state constants
INITIAL_SESSION_ID: Final[int] = 0
UI_QUEUE_POLL_INTERVAL_MS: Final[int] = 50
WORKER_JOIN_TIMEOUT_SECONDS: Final[float] = 3.0
WORKER_THREAD_NAME: Final[str] = "ResumeFlowDownloadWorker"

PROGRESS_MIN_VALUE: Final[float] = 0.0
PROGRESS_MAX_VALUE: Final[float] = 1.0
PERCENTAGE_DIVISOR: Final[float] = 100.0

STATE_NORMAL: Final[str] = "normal"
STATE_DISABLED: Final[str] = "disabled"
STATE_READONLY: Final[str] = "readonly"

LOG_START_INDEX: Final[str] = "1.0"
LOG_END_INDEX: Final[str] = "end"
ENTRY_START_INDEX: Final[int] = 0
ENTRY_END_INDEX: Final[str] = "end"
WM_DELETE_WINDOW_PROTOCOL: Final[str] = "WM_DELETE_WINDOW"
TEXT_WRAP_WORD: Final[str] = "word"
ANCHOR_WEST: Final[str] = "w"
ANCHOR_EAST: Final[str] = "e"
STICKY_EW: Final[str] = "ew"
STICKY_NSEW: Final[str] = "nsew"
STICKY_W: Final[str] = "w"
STICKY_E: Final[str] = "e"

ACTIVE_DOWNLOAD_STATES: Final[frozenset[DownloadState]] = frozenset(
    {
        DownloadState.CONNECTING,
        DownloadState.DOWNLOADING,
        DownloadState.RETRYING,
    }
)

# Log formatting & level styling
LOG_TIMESTAMP_FORMAT: Final[str] = "%H:%M:%S"
LOG_LINE_TEMPLATE: Final[str] = "[{timestamp}] {prefix} {message}\n"

LOG_LEVEL_PREFIXES: Final[dict[LogLevel, str]] = {
    LogLevel.INFO: "[BİLGİ]",
    LogLevel.SUCCESS: "[BAŞARILI]",
    LogLevel.WARNING: "[UYARI]",
    LogLevel.ERROR: "[HATA]",
}

LOG_LEVEL_TAGS: Final[dict[LogLevel, str]] = {
    LogLevel.INFO: "log_info",
    LogLevel.SUCCESS: "log_success",
    LogLevel.WARNING: "log_warning",
    LogLevel.ERROR: "log_error",
}

LOG_LEVEL_COLORS: Final[dict[LogLevel, str]] = {
    LogLevel.INFO: COLOR_TEXT_PRIMARY,
    LogLevel.SUCCESS: COLOR_SUCCESS,
    LogLevel.WARNING: COLOR_WARNING,
    LogLevel.ERROR: COLOR_DANGER,
}

# Status badge styling: DownloadState -> (Turkish label, background color, text color)
STATUS_BADGE_STYLES: Final[dict[DownloadState, tuple[str, str, str]]] = {
    DownloadState.IDLE: ("Hazır", COLOR_NEUTRAL_BADGE_BG, COLOR_TEXT_PRIMARY),
    DownloadState.CONNECTING: ("Bağlanıyor", COLOR_INFO_BG, COLOR_INFO),
    DownloadState.DOWNLOADING: ("İndiriliyor", COLOR_INFO_BG, COLOR_INFO),
    DownloadState.PAUSED: ("Duraklatıldı", COLOR_WARNING_BG, COLOR_WARNING),
    DownloadState.RETRYING: ("Yeniden Deneniyor", COLOR_WARNING_BG, COLOR_WARNING),
    DownloadState.COMPLETED: ("Tamamlandı", COLOR_SUCCESS_BG, COLOR_SUCCESS),
    DownloadState.CANCELLED: ("İptal Edildi", COLOR_NEUTRAL_BADGE_BG, COLOR_TEXT_SECONDARY),
    DownloadState.ERROR: ("Hata", COLOR_DANGER_BG, COLOR_DANGER),
    DownloadState.RESUME_UNSUPPORTED: ("Desteklenmiyor", COLOR_WARNING_BG, COLOR_WARNING),
}

# File dialog configuration
FILE_DIALOG_TITLE: Final[str] = "Yarım Kalan Dosyayı Seçin"
FILE_DIALOG_TYPES: Final[tuple[tuple[str, str], ...]] = (
    ("Yarım İndirme Dosyaları", "*.crdownload *.part *.partial *.download"),
    ("Tüm Dosyalar", "*.*"),
)

# Turkish UI Labels & Texts
TEXT_APP_SUBTITLE: Final[str] = "Büyük dosyalar için güvenli kaldığı yerden devam ettirme"

TEXT_SECTION_FILE: Final[str] = "1. Eksik Dosya Seçimi"
TEXT_SECTION_URL: Final[str] = "2. İndirme Bağlantısı (URL)"
TEXT_SECTION_PROGRESS: Final[str] = "3. Canlı İlerleme ve İstatistikler"
TEXT_SECTION_LOG: Final[str] = "4. Durum ve İşlem Günlüğü"

TEXT_BTN_SELECT_FILE: Final[str] = "Dosya Seç"
TEXT_BTN_PASTE_URL: Final[str] = "Yapıştır"
TEXT_BTN_START: Final[str] = "Başlat / Devam Et"
TEXT_BTN_PAUSE: Final[str] = "Duraklat"
TEXT_BTN_CANCEL: Final[str] = "İptal"
TEXT_BTN_CLEAR_LOG: Final[str] = "Temizle"

TEXT_PLACEHOLDER_FILE: Final[str] = "Henüz bir dosya seçilmedi..."
TEXT_PLACEHOLDER_URL: Final[str] = "Yeni veya güncel indirme bağlantısını buraya yapıştırın..."

TEXT_FILE_SIZE_PREFIX: Final[str] = "Mevcut Boyut:"
TEXT_FILE_SIZE_EMPTY: Final[str] = "Mevcut Boyut: --"
TEXT_FILE_SIZE_TEMPLATE: Final[str] = "{prefix} {size}"
TEXT_PARTIAL_BADGE: Final[str] = "Geçici Uzantı Algılandı"
TEXT_AUTO_CLEAN_CHECKBOX: Final[str] = (
    "İndirme tamamlandığında .crdownload / geçici uzantıyı otomatik temizle"
)

TEXT_METRIC_TRANSFERRED: Final[str] = "İndirilen / Toplam"
TEXT_METRIC_SPEED: Final[str] = "Anlık Hız"
TEXT_METRIC_ETA: Final[str] = "Tahmini Kalan Süre"

TEXT_UNKNOWN_VALUE: Final[str] = "--"
TEXT_PERCENT_TEMPLATE: Final[str] = "% {value:.2f}"
TEXT_TRANSFERRED_TEMPLATE: Final[str] = "{downloaded} / {total}"
TEXT_INITIAL_PERCENT: Final[str] = "% 0.00"
TEXT_INITIAL_SPEED: Final[str] = "0 B/s"

# UI log messages
MSG_UI_READY: Final[str] = (
    "ResumeFlow hazır. Yarım kalan dosyanızı seçin ve güncel indirme bağlantısını yapıştırın."
)
MSG_UI_FILE_SELECTED: Final[str] = "Dosya seçildi: {filename} ({size})"
MSG_UI_FILE_READ_FAILED: Final[str] = "Seçilen dosyanın boyutu okunamadı: {error}"
MSG_UI_CLIPBOARD_PASTED: Final[str] = "İndirme bağlantısı panodan yapıştırıldı."
MSG_UI_CLIPBOARD_EMPTY: Final[str] = "Panoda yapıştırılabilecek metin bulunamadı."
MSG_UI_PAUSE_REQUESTED: Final[str] = "Duraklatma isteği gönderildi, tampon veriler diske yazılıyor..."
MSG_UI_CANCEL_REQUESTED: Final[str] = "İptal isteği gönderildi, bağlantı güvenli şekilde kapatılıyor..."
MSG_UI_NO_FILE_SELECTED: Final[str] = "Lütfen önce devam ettirmek istediğiniz yarım kalan dosyayı seçin."
MSG_UI_FILE_MISSING: Final[str] = "Seçilen dosya artık diskte bulunamıyor. Lütfen geçerli bir dosya seçin."
MSG_UNEXPECTED_WORKER_ERROR: Final[str] = (
    "İndirme sırasında beklenmeyen bir hata oluştu: {error}"
)

# Modal dialog titles & messages
DIALOG_TITLE_WARNING: Final[str] = "Uyarı"
DIALOG_TITLE_ERROR: Final[str] = "İndirme Hatası"
DIALOG_TITLE_COMPLETED: Final[str] = "İndirme Tamamlandı"
DIALOG_TITLE_RESUME_UNSUPPORTED: Final[str] = "Devam Etme Desteklenmiyor"
DIALOG_TITLE_RENAME_PROMPT: Final[str] = "Geçici Uzantıyı Temizle"
DIALOG_TITLE_EXIT_CONFIRM: Final[str] = "Çıkış Onayı"

DIALOG_MSG_RESUME_UNSUPPORTED: Final[str] = (
    "Sunucu kaldığı yerden devam etmeyi (HTTP 206 Partial Content) desteklemiyor ve "
    "dosyayı baştan (HTTP 200 OK) göndermeye çalıştı.\n\n"
    "Mevcut dosyanızın üzerine yazılmadı ve herhangi bir değişiklik yapılmadı.\n"
    "Lütfen devam etmeyi destekleyen güncel bir indirme bağlantısı deneyin."
)

DIALOG_MSG_RENAME_PROMPT: Final[str] = (
    "İndirme başarıyla tamamlandı!\n\n"
    "Dosyanın sonundaki geçici uzantıyı kaldırıp yeniden adlandırmak ister misiniz?\n\n"
    "Mevcut ad: {current_name}"
)

DIALOG_MSG_COMPLETED_WITH_RENAME: Final[str] = (
    "İndirme başarıyla tamamlandı!\n\n{rename_message}"
)

DIALOG_MSG_EXIT_CONFIRM: Final[str] = (
    "Şu anda aktif bir indirme işlemi sürüyor.\n\n"
    "Çıkmak istediğinize emin misiniz? İndirme güvenli şekilde duraklatılacak ve "
    "şu ana kadar indirilen veriler korunacaktır."
)
