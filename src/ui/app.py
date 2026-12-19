"""Modern, thread-safe CustomTkinter desktop application for ResumeFlow."""

from __future__ import annotations

import os
import queue
import threading
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox
from typing import Any, Optional

import customtkinter as ctk

from src.constants import (
    APP_NAME,
    APP_VERSION,
    PERCENTAGE_MAX,
    ZERO_BYTES,
    ZERO_SPEED,
    DownloadState,
    LogLevel,
)
from src.downloader import ResumableDownloader
from src.models import DownloadProgress, DownloadResult
from src.ui.theme import (
    ACTION_BUTTON_HEIGHT,
    ACTION_COLUMN_COUNT,
    ANCHOR_EAST,
    ANCHOR_WEST,
    APPEARANCE_MODE,
    BADGE_CORNER_RADIUS,
    BADGE_PAD_X,
    BADGE_PAD_Y,
    BUTTON_CORNER_RADIUS,
    BUTTON_HEIGHT,
    CARD_BORDER_WIDTH,
    CARD_CORNER_RADIUS,
    CHECKBOX_CORNER_RADIUS,
    CHECKBOX_HEIGHT,
    CHECKBOX_WIDTH,
    COLOR_ACCENT,
    COLOR_ACCENT_HOVER,
    COLOR_BG_CARD,
    COLOR_BG_INPUT,
    COLOR_BG_LOG,
    COLOR_BG_MAIN,
    COLOR_BG_METRIC,
    COLOR_BORDER,
    COLOR_BORDER_SUBTLE,
    COLOR_DANGER,
    COLOR_DANGER_HOVER,
    COLOR_PARTIAL_BADGE_BG,
    COLOR_PARTIAL_BADGE_TEXT,
    COLOR_PROGRESS_COMPLETE,
    COLOR_PROGRESS_FILL,
    COLOR_PROGRESS_TRACK,
    COLOR_SECONDARY_BTN,
    COLOR_SECONDARY_BTN_HOVER,
    COLOR_TEXT_MUTED,
    COLOR_TEXT_ON_ACCENT,
    COLOR_TEXT_ON_WARNING,
    COLOR_TEXT_PRIMARY,
    COLOR_TEXT_SECONDARY,
    COLOR_WARNING,
    COLOR_WARNING_HOVER,
    DEFAULT_COLOR_THEME,
    DIALOG_MSG_COMPLETED_WITH_RENAME,
    DIALOG_MSG_EXIT_CONFIRM,
    DIALOG_MSG_RENAME_PROMPT,
    DIALOG_MSG_RESUME_UNSUPPORTED,
    DIALOG_TITLE_COMPLETED,
    DIALOG_TITLE_ERROR,
    DIALOG_TITLE_EXIT_CONFIRM,
    DIALOG_TITLE_RENAME_PROMPT,
    DIALOG_TITLE_RESUME_UNSUPPORTED,
    DIALOG_TITLE_WARNING,
    ENTRY_END_INDEX,
    ENTRY_START_INDEX,
    FILE_DIALOG_TITLE,
    FILE_DIALOG_TYPES,
    FONT_FAMILY,
    FONT_FAMILY_MONO,
    FONT_SIZE_BADGE,
    FONT_SIZE_BODY,
    FONT_SIZE_BUTTON,
    FONT_SIZE_LOG,
    FONT_SIZE_METRIC_LABEL,
    FONT_SIZE_METRIC_VALUE,
    FONT_SIZE_PERCENT,
    FONT_SIZE_SECTION,
    FONT_SIZE_SMALL,
    FONT_SIZE_SUBTITLE,
    FONT_SIZE_TITLE,
    FONT_WEIGHT_BOLD,
    FONT_WEIGHT_NORMAL,
    GRID_UNIFORM_ACTIONS,
    GRID_UNIFORM_METRICS,
    GRID_WEIGHT_EXPAND,
    GRID_WEIGHT_NONE,
    INITIAL_SESSION_ID,
    INPUT_BORDER_WIDTH,
    INPUT_CORNER_RADIUS,
    INPUT_HEIGHT,
    LOG_CARD_ROW_INDEX,
    LOG_CORNER_RADIUS,
    LOG_END_INDEX,
    LOG_LEVEL_COLORS,
    LOG_LEVEL_PREFIXES,
    LOG_LEVEL_TAGS,
    LOG_LINE_TEMPLATE,
    LOG_MIN_HEIGHT,
    LOG_START_INDEX,
    LOG_TIMESTAMP_FORMAT,
    METRIC_COLUMN_COUNT,
    METRIC_CORNER_RADIUS,
    MSG_UI_CANCEL_REQUESTED,
    MSG_UI_CLIPBOARD_EMPTY,
    MSG_UI_CLIPBOARD_PASTED,
    MSG_UI_FILE_MISSING,
    MSG_UI_FILE_READ_FAILED,
    MSG_UI_FILE_SELECTED,
    MSG_UI_NO_FILE_SELECTED,
    MSG_UI_PAUSE_REQUESTED,
    MSG_UI_READY,
    MSG_UNEXPECTED_WORKER_ERROR,
    PAD_CARD_GAP,
    PAD_CARD_X,
    PAD_CARD_Y,
    PAD_INNER_LG,
    PAD_INNER_MD,
    PAD_INNER_SM,
    PAD_INNER_XS,
    PAD_OUTER_X,
    PAD_OUTER_Y,
    PAD_ZERO,
    PASTE_BUTTON_WIDTH,
    PERCENTAGE_DIVISOR,
    PICKER_BUTTON_WIDTH,
    PROGRESS_BAR_CORNER_RADIUS,
    PROGRESS_BAR_HEIGHT,
    PROGRESS_MAX_VALUE,
    PROGRESS_MIN_VALUE,
    SMALL_BUTTON_CORNER_RADIUS,
    SMALL_BUTTON_HEIGHT,
    SMALL_BUTTON_WIDTH,
    STATE_DISABLED,
    STATE_NORMAL,
    STATE_READONLY,
    STATUS_BADGE_STYLES,
    STICKY_E,
    STICKY_EW,
    STICKY_NSEW,
    STICKY_W,
    TEXT_APP_SUBTITLE,
    TEXT_AUTO_CLEAN_CHECKBOX,
    TEXT_BTN_CANCEL,
    TEXT_BTN_CLEAR_LOG,
    TEXT_BTN_PASTE_URL,
    TEXT_BTN_PAUSE,
    TEXT_BTN_SELECT_FILE,
    TEXT_BTN_START,
    TEXT_FILE_SIZE_EMPTY,
    TEXT_FILE_SIZE_PREFIX,
    TEXT_FILE_SIZE_TEMPLATE,
    TEXT_INITIAL_PERCENT,
    TEXT_INITIAL_SPEED,
    TEXT_METRIC_ETA,
    TEXT_METRIC_SPEED,
    TEXT_METRIC_TRANSFERRED,
    TEXT_PARTIAL_BADGE,
    TEXT_PERCENT_TEMPLATE,
    TEXT_PLACEHOLDER_FILE,
    TEXT_PLACEHOLDER_URL,
    TEXT_SECTION_FILE,
    TEXT_SECTION_LOG,
    TEXT_SECTION_PROGRESS,
    TEXT_SECTION_URL,
    TEXT_TRANSFERRED_TEMPLATE,
    TEXT_UNKNOWN_VALUE,
    TEXT_WRAP_WORD,
    UI_QUEUE_POLL_INTERVAL_MS,
    WINDOW_GEOMETRY_TEMPLATE,
    WINDOW_HEIGHT,
    WINDOW_MIN_HEIGHT,
    WINDOW_MIN_WIDTH,
    WINDOW_TITLE_TEMPLATE,
    WINDOW_WIDTH,
    WM_DELETE_WINDOW_PROTOCOL,
    WORKER_JOIN_TIMEOUT_SECONDS,
    WORKER_THREAD_NAME,
    UIEventType,
)
from src.utils import (
    format_bytes,
    format_eta,
    format_speed,
    has_partial_extension,
    rename_completed_file,
    validate_url,
)

UIEvent = tuple[int, UIEventType, Any]


class ResumeFlowApp(ctk.CTk):
    """Main desktop window for the ResumeFlow resumable download manager."""

    def __init__(self) -> None:
        ctk.set_appearance_mode(APPEARANCE_MODE)
        ctk.set_default_color_theme(DEFAULT_COLOR_THEME)
        super().__init__()

        self._selected_file_path: str = ""
        self._downloader: Optional[ResumableDownloader] = None
        self._worker_thread: Optional[threading.Thread] = None
        self._session_id: int = INITIAL_SESSION_ID
        self._ui_queue: queue.Queue[UIEvent] = queue.Queue()
        self._poll_after_id: Optional[str] = None
        self._is_closing: bool = False
        self._auto_clean_var: tk.BooleanVar = tk.BooleanVar(value=True)

        self._configure_window()
        self._init_fonts()
        self._build_layout()
        self._set_status_badge(DownloadState.IDLE)
        self._set_controls_for_active(is_active=False)
        self._append_log(LogLevel.INFO, MSG_UI_READY)

        self.protocol(WM_DELETE_WINDOW_PROTOCOL, self._on_close)
        self._schedule_queue_poll()

    def _configure_window(self) -> None:
        """Configure root window title, geometry, background, and grid weights."""
        self.title(WINDOW_TITLE_TEMPLATE.format(app_name=APP_NAME, version=APP_VERSION))
        self.geometry(
            WINDOW_GEOMETRY_TEMPLATE.format(width=WINDOW_WIDTH, height=WINDOW_HEIGHT)
        )
        self.minsize(WINDOW_MIN_WIDTH, WINDOW_MIN_HEIGHT)
        self.configure(fg_color=COLOR_BG_MAIN)
        self.grid_columnconfigure(0, weight=GRID_WEIGHT_EXPAND)
        self.grid_rowconfigure(0, weight=GRID_WEIGHT_EXPAND)

    def _init_fonts(self) -> None:
        """Create reusable CTkFont instances for consistent typography."""
        self._font_title = ctk.CTkFont(
            family=FONT_FAMILY, size=FONT_SIZE_TITLE, weight=FONT_WEIGHT_BOLD
        )
        self._font_subtitle = ctk.CTkFont(
            family=FONT_FAMILY, size=FONT_SIZE_SUBTITLE, weight=FONT_WEIGHT_NORMAL
        )
        self._font_section = ctk.CTkFont(
            family=FONT_FAMILY, size=FONT_SIZE_SECTION, weight=FONT_WEIGHT_BOLD
        )
        self._font_body = ctk.CTkFont(
            family=FONT_FAMILY, size=FONT_SIZE_BODY, weight=FONT_WEIGHT_NORMAL
        )
        self._font_small = ctk.CTkFont(
            family=FONT_FAMILY, size=FONT_SIZE_SMALL, weight=FONT_WEIGHT_NORMAL
        )
        self._font_badge = ctk.CTkFont(
            family=FONT_FAMILY, size=FONT_SIZE_BADGE, weight=FONT_WEIGHT_BOLD
        )
        self._font_metric_label = ctk.CTkFont(
            family=FONT_FAMILY, size=FONT_SIZE_METRIC_LABEL, weight=FONT_WEIGHT_NORMAL
        )
        self._font_metric_value = ctk.CTkFont(
            family=FONT_FAMILY, size=FONT_SIZE_METRIC_VALUE, weight=FONT_WEIGHT_BOLD
        )
        self._font_percent = ctk.CTkFont(
            family=FONT_FAMILY, size=FONT_SIZE_PERCENT, weight=FONT_WEIGHT_BOLD
        )
        self._font_button = ctk.CTkFont(
            family=FONT_FAMILY, size=FONT_SIZE_BUTTON, weight=FONT_WEIGHT_BOLD
        )
        self._font_log = ctk.CTkFont(
            family=FONT_FAMILY_MONO, size=FONT_SIZE_LOG, weight=FONT_WEIGHT_NORMAL
        )

    def _build_layout(self) -> None:
        """Assemble the vertical card layout inside the main container."""
        self._main_container = ctk.CTkFrame(self, fg_color=COLOR_BG_MAIN)
        self._main_container.grid(
            row=0,
            column=0,
            sticky=STICKY_NSEW,
            padx=PAD_OUTER_X,
            pady=PAD_OUTER_Y,
        )
        self._main_container.grid_columnconfigure(0, weight=GRID_WEIGHT_EXPAND)
        self._main_container.grid_rowconfigure(LOG_CARD_ROW_INDEX, weight=GRID_WEIGHT_EXPAND)

        self._build_header(parent=self._main_container, row=0)
        self._build_file_card(parent=self._main_container, row=1)
        self._build_url_card(parent=self._main_container, row=2)
        self._build_progress_card(parent=self._main_container, row=3)
        self._build_action_row(parent=self._main_container, row=4)
        self._build_log_card(parent=self._main_container, row=LOG_CARD_ROW_INDEX)

    def _create_card(self, parent: ctk.CTkFrame, row: int, expand_vertical: bool = False) -> ctk.CTkFrame:
        """Create a consistently styled elevated card frame."""
        card = ctk.CTkFrame(
            parent,
            fg_color=COLOR_BG_CARD,
            border_color=COLOR_BORDER,
            border_width=CARD_BORDER_WIDTH,
            corner_radius=CARD_CORNER_RADIUS,
        )
        card.grid(
            row=row,
            column=0,
            sticky=STICKY_NSEW if expand_vertical else STICKY_EW,
            pady=(PAD_ZERO, PAD_CARD_GAP if not expand_vertical else PAD_ZERO),
        )
        card.grid_columnconfigure(0, weight=GRID_WEIGHT_EXPAND)
        return card

    def _build_header(self, parent: ctk.CTkFrame, row: int) -> None:
        """Build the top header with title, subtitle, and status badge pill."""
        header = ctk.CTkFrame(parent, fg_color=COLOR_BG_MAIN)
        header.grid(row=row, column=0, sticky=STICKY_EW, pady=(PAD_ZERO, PAD_CARD_GAP))
        header.grid_columnconfigure(0, weight=GRID_WEIGHT_EXPAND)

        title_block = ctk.CTkFrame(header, fg_color=COLOR_BG_MAIN)
        title_block.grid(row=0, column=0, sticky=STICKY_W)

        title_label = ctk.CTkLabel(
            title_block,
            text=APP_NAME,
            font=self._font_title,
            text_color=COLOR_TEXT_PRIMARY,
            anchor=ANCHOR_WEST,
        )
        title_label.grid(row=0, column=0, sticky=STICKY_W)

        subtitle_label = ctk.CTkLabel(
            title_block,
            text=TEXT_APP_SUBTITLE,
            font=self._font_subtitle,
            text_color=COLOR_TEXT_SECONDARY,
            anchor=ANCHOR_WEST,
        )
        subtitle_label.grid(row=1, column=0, sticky=STICKY_W)

        self._status_badge_frame = ctk.CTkFrame(
            header,
            corner_radius=BADGE_CORNER_RADIUS,
        )
        self._status_badge_frame.grid(row=0, column=1, sticky=STICKY_E)

        self._status_badge_label = ctk.CTkLabel(
            self._status_badge_frame,
            text="",
            font=self._font_badge,
        )
        self._status_badge_label.pack(padx=BADGE_PAD_X, pady=BADGE_PAD_Y)

    def _build_file_card(self, parent: ctk.CTkFrame, row: int) -> None:
        """Build Card 1: partial file picker, readonly path display, and file size info."""
        card = self._create_card(parent, row=row)

        section_label = ctk.CTkLabel(
            card,
            text=TEXT_SECTION_FILE,
            font=self._font_section,
            text_color=COLOR_TEXT_PRIMARY,
            anchor=ANCHOR_WEST,
        )
        section_label.grid(
            row=0,
            column=0,
            sticky=STICKY_EW,
            padx=PAD_CARD_X,
            pady=(PAD_CARD_Y, PAD_INNER_SM),
        )

        picker_row = ctk.CTkFrame(card, fg_color=COLOR_BG_CARD)
        picker_row.grid(
            row=1,
            column=0,
            sticky=STICKY_EW,
            padx=PAD_CARD_X,
            pady=(PAD_ZERO, PAD_INNER_SM),
        )
        picker_row.grid_columnconfigure(0, weight=GRID_WEIGHT_EXPAND)

        self._file_entry = ctk.CTkEntry(
            picker_row,
            height=INPUT_HEIGHT,
            corner_radius=INPUT_CORNER_RADIUS,
            border_width=INPUT_BORDER_WIDTH,
            border_color=COLOR_BORDER,
            fg_color=COLOR_BG_INPUT,
            text_color=COLOR_TEXT_PRIMARY,
            placeholder_text=TEXT_PLACEHOLDER_FILE,
            placeholder_text_color=COLOR_TEXT_MUTED,
            font=self._font_body,
            state=STATE_READONLY,
        )
        self._file_entry.grid(row=0, column=0, sticky=STICKY_EW, padx=(PAD_ZERO, PAD_INNER_SM))

        self._select_file_btn = ctk.CTkButton(
            picker_row,
            text=TEXT_BTN_SELECT_FILE,
            width=PICKER_BUTTON_WIDTH,
            height=BUTTON_HEIGHT,
            corner_radius=BUTTON_CORNER_RADIUS,
            fg_color=COLOR_SECONDARY_BTN,
            hover_color=COLOR_SECONDARY_BTN_HOVER,
            text_color=COLOR_TEXT_PRIMARY,
            font=self._font_button,
            command=self._on_select_file,
        )
        self._select_file_btn.grid(row=0, column=1, sticky=STICKY_E)

        info_row = ctk.CTkFrame(card, fg_color=COLOR_BG_CARD)
        info_row.grid(
            row=2,
            column=0,
            sticky=STICKY_EW,
            padx=PAD_CARD_X,
            pady=(PAD_ZERO, PAD_CARD_Y),
        )
        info_row.grid_columnconfigure(0, weight=GRID_WEIGHT_EXPAND)

        self._file_size_label = ctk.CTkLabel(
            info_row,
            text=TEXT_FILE_SIZE_EMPTY,
            font=self._font_small,
            text_color=COLOR_TEXT_SECONDARY,
            anchor=ANCHOR_WEST,
        )
        self._file_size_label.grid(row=0, column=0, sticky=STICKY_W)

        self._partial_badge_frame = ctk.CTkFrame(
            info_row,
            fg_color=COLOR_PARTIAL_BADGE_BG,
            corner_radius=BADGE_CORNER_RADIUS,
        )
        self._partial_badge_label = ctk.CTkLabel(
            self._partial_badge_frame,
            text=TEXT_PARTIAL_BADGE,
            font=self._font_badge,
            text_color=COLOR_PARTIAL_BADGE_TEXT,
        )
        self._partial_badge_label.pack(padx=PAD_INNER_MD, pady=PAD_INNER_XS)

    def _build_url_card(self, parent: ctk.CTkFrame, row: int) -> None:
        """Build Card 2: download URL input, clipboard paste button, and auto-clean option."""
        card = self._create_card(parent, row=row)

        section_label = ctk.CTkLabel(
            card,
            text=TEXT_SECTION_URL,
            font=self._font_section,
            text_color=COLOR_TEXT_PRIMARY,
            anchor=ANCHOR_WEST,
        )
        section_label.grid(
            row=0,
            column=0,
            sticky=STICKY_EW,
            padx=PAD_CARD_X,
            pady=(PAD_CARD_Y, PAD_INNER_SM),
        )

        url_row = ctk.CTkFrame(card, fg_color=COLOR_BG_CARD)
        url_row.grid(
            row=1,
            column=0,
            sticky=STICKY_EW,
            padx=PAD_CARD_X,
            pady=(PAD_ZERO, PAD_INNER_SM),
        )
        url_row.grid_columnconfigure(0, weight=GRID_WEIGHT_EXPAND)

        self._url_entry = ctk.CTkEntry(
            url_row,
            height=INPUT_HEIGHT,
            corner_radius=INPUT_CORNER_RADIUS,
            border_width=INPUT_BORDER_WIDTH,
            border_color=COLOR_BORDER,
            fg_color=COLOR_BG_INPUT,
            text_color=COLOR_TEXT_PRIMARY,
            placeholder_text=TEXT_PLACEHOLDER_URL,
            placeholder_text_color=COLOR_TEXT_MUTED,
            font=self._font_body,
        )
        self._url_entry.grid(row=0, column=0, sticky=STICKY_EW, padx=(PAD_ZERO, PAD_INNER_SM))

        self._paste_btn = ctk.CTkButton(
            url_row,
            text=TEXT_BTN_PASTE_URL,
            width=PASTE_BUTTON_WIDTH,
            height=BUTTON_HEIGHT,
            corner_radius=BUTTON_CORNER_RADIUS,
            fg_color=COLOR_SECONDARY_BTN,
            hover_color=COLOR_SECONDARY_BTN_HOVER,
            text_color=COLOR_TEXT_PRIMARY,
            font=self._font_button,
            command=self._on_paste_url,
        )
        self._paste_btn.grid(row=0, column=1, sticky=STICKY_E)

        self._auto_clean_checkbox = ctk.CTkCheckBox(
            card,
            text=TEXT_AUTO_CLEAN_CHECKBOX,
            variable=self._auto_clean_var,
            font=self._font_small,
            text_color=COLOR_TEXT_SECONDARY,
            fg_color=COLOR_ACCENT,
            hover_color=COLOR_ACCENT_HOVER,
            border_color=COLOR_BORDER,
            corner_radius=CHECKBOX_CORNER_RADIUS,
            checkbox_width=CHECKBOX_WIDTH,
            checkbox_height=CHECKBOX_HEIGHT,
        )
        self._auto_clean_checkbox.grid(
            row=2,
            column=0,
            sticky=STICKY_W,
            padx=PAD_CARD_X,
            pady=(PAD_INNER_XS, PAD_CARD_Y),
        )

    def _build_progress_card(self, parent: ctk.CTkFrame, row: int) -> None:
        """Build Card 3: progress bar, percentage label, and 3-column live metrics grid."""
        card = self._create_card(parent, row=row)

        top_row = ctk.CTkFrame(card, fg_color=COLOR_BG_CARD)
        top_row.grid(
            row=0,
            column=0,
            sticky=STICKY_EW,
            padx=PAD_CARD_X,
            pady=(PAD_CARD_Y, PAD_INNER_SM),
        )
        top_row.grid_columnconfigure(0, weight=GRID_WEIGHT_EXPAND)

        section_label = ctk.CTkLabel(
            top_row,
            text=TEXT_SECTION_PROGRESS,
            font=self._font_section,
            text_color=COLOR_TEXT_PRIMARY,
            anchor=ANCHOR_WEST,
        )
        section_label.grid(row=0, column=0, sticky=STICKY_W)

        self._percent_label = ctk.CTkLabel(
            top_row,
            text=TEXT_INITIAL_PERCENT,
            font=self._font_percent,
            text_color=COLOR_TEXT_PRIMARY,
            anchor=ANCHOR_EAST,
        )
        self._percent_label.grid(row=0, column=1, sticky=STICKY_E)

        self._progress_bar = ctk.CTkProgressBar(
            card,
            height=PROGRESS_BAR_HEIGHT,
            corner_radius=PROGRESS_BAR_CORNER_RADIUS,
            fg_color=COLOR_PROGRESS_TRACK,
            progress_color=COLOR_PROGRESS_FILL,
        )
        self._progress_bar.set(PROGRESS_MIN_VALUE)
        self._progress_bar.grid(
            row=1,
            column=0,
            sticky=STICKY_EW,
            padx=PAD_CARD_X,
            pady=(PAD_ZERO, PAD_INNER_MD),
        )

        metrics_grid = ctk.CTkFrame(card, fg_color=COLOR_BG_CARD)
        metrics_grid.grid(
            row=2,
            column=0,
            sticky=STICKY_EW,
            padx=PAD_CARD_X,
            pady=(PAD_ZERO, PAD_CARD_Y),
        )
        for col_index in range(METRIC_COLUMN_COUNT):
            metrics_grid.grid_columnconfigure(
                col_index,
                weight=GRID_WEIGHT_EXPAND,
                uniform=GRID_UNIFORM_METRICS,
            )

        self._metric_transferred_value = self._create_metric_tile(
            parent=metrics_grid,
            column=0,
            label_text=TEXT_METRIC_TRANSFERRED,
            initial_value=TEXT_UNKNOWN_VALUE,
            padx=(PAD_ZERO, PAD_INNER_SM),
        )
        self._metric_speed_value = self._create_metric_tile(
            parent=metrics_grid,
            column=1,
            label_text=TEXT_METRIC_SPEED,
            initial_value=TEXT_INITIAL_SPEED,
            padx=(PAD_INNER_XS, PAD_INNER_XS),
        )
        self._metric_eta_value = self._create_metric_tile(
            parent=metrics_grid,
            column=2,
            label_text=TEXT_METRIC_ETA,
            initial_value=TEXT_UNKNOWN_VALUE,
            padx=(PAD_INNER_SM, PAD_ZERO),
        )

    def _create_metric_tile(
        self,
        parent: ctk.CTkFrame,
        column: int,
        label_text: str,
        initial_value: str,
        padx: tuple[int, int],
    ) -> ctk.CTkLabel:
        """Create a single metric tile inside the live statistics grid."""
        tile = ctk.CTkFrame(
            parent,
            fg_color=COLOR_BG_METRIC,
            border_color=COLOR_BORDER_SUBTLE,
            border_width=CARD_BORDER_WIDTH,
            corner_radius=METRIC_CORNER_RADIUS,
        )
        tile.grid(row=0, column=column, sticky=STICKY_EW, padx=padx)
        tile.grid_columnconfigure(0, weight=GRID_WEIGHT_EXPAND)

        title = ctk.CTkLabel(
            tile,
            text=label_text,
            font=self._font_metric_label,
            text_color=COLOR_TEXT_SECONDARY,
            anchor=ANCHOR_WEST,
        )
        title.grid(
            row=0,
            column=0,
            sticky=STICKY_EW,
            padx=PAD_INNER_MD,
            pady=(PAD_INNER_SM, PAD_ZERO),
        )

        value_label = ctk.CTkLabel(
            tile,
            text=initial_value,
            font=self._font_metric_value,
            text_color=COLOR_TEXT_PRIMARY,
            anchor=ANCHOR_WEST,
        )
        value_label.grid(
            row=1,
            column=0,
            sticky=STICKY_EW,
            padx=PAD_INNER_MD,
            pady=(PAD_INNER_XS, PAD_INNER_SM),
        )
        return value_label

    def _build_action_row(self, parent: ctk.CTkFrame, row: int) -> None:
        """Build the primary action button row: Start/Resume, Pause, Cancel."""
        action_frame = ctk.CTkFrame(parent, fg_color=COLOR_BG_MAIN)
        action_frame.grid(row=row, column=0, sticky=STICKY_EW, pady=(PAD_ZERO, PAD_CARD_GAP))
        for col_index in range(ACTION_COLUMN_COUNT):
            action_frame.grid_columnconfigure(
                col_index,
                weight=GRID_WEIGHT_EXPAND,
                uniform=GRID_UNIFORM_ACTIONS,
            )

        self._start_btn = ctk.CTkButton(
            action_frame,
            text=TEXT_BTN_START,
            height=ACTION_BUTTON_HEIGHT,
            corner_radius=BUTTON_CORNER_RADIUS,
            fg_color=COLOR_ACCENT,
            hover_color=COLOR_ACCENT_HOVER,
            text_color=COLOR_TEXT_ON_ACCENT,
            font=self._font_button,
            command=self._on_start_download,
        )
        self._start_btn.grid(row=0, column=0, sticky=STICKY_EW, padx=(PAD_ZERO, PAD_INNER_SM))

        self._pause_btn = ctk.CTkButton(
            action_frame,
            text=TEXT_BTN_PAUSE,
            height=ACTION_BUTTON_HEIGHT,
            corner_radius=BUTTON_CORNER_RADIUS,
            fg_color=COLOR_WARNING,
            hover_color=COLOR_WARNING_HOVER,
            text_color=COLOR_TEXT_ON_WARNING,
            font=self._font_button,
            command=self._on_pause_download,
        )
        self._pause_btn.grid(row=0, column=1, sticky=STICKY_EW, padx=(PAD_INNER_XS, PAD_INNER_XS))

        self._cancel_btn = ctk.CTkButton(
            action_frame,
            text=TEXT_BTN_CANCEL,
            height=ACTION_BUTTON_HEIGHT,
            corner_radius=BUTTON_CORNER_RADIUS,
            fg_color=COLOR_DANGER,
            hover_color=COLOR_DANGER_HOVER,
            text_color=COLOR_TEXT_ON_ACCENT,
            font=self._font_button,
            command=self._on_cancel_download,
        )
        self._cancel_btn.grid(row=0, column=2, sticky=STICKY_EW, padx=(PAD_INNER_SM, PAD_ZERO))

    def _build_log_card(self, parent: ctk.CTkFrame, row: int) -> None:
        """Build Card 4: scrollable color-coded status/event log panel."""
        card = self._create_card(parent, row=row, expand_vertical=True)
        card.grid_rowconfigure(1, weight=GRID_WEIGHT_EXPAND)

        header_row = ctk.CTkFrame(card, fg_color=COLOR_BG_CARD)
        header_row.grid(
            row=0,
            column=0,
            sticky=STICKY_EW,
            padx=PAD_CARD_X,
            pady=(PAD_CARD_Y, PAD_INNER_SM),
        )
        header_row.grid_columnconfigure(0, weight=GRID_WEIGHT_EXPAND)

        section_label = ctk.CTkLabel(
            header_row,
            text=TEXT_SECTION_LOG,
            font=self._font_section,
            text_color=COLOR_TEXT_PRIMARY,
            anchor=ANCHOR_WEST,
        )
        section_label.grid(row=0, column=0, sticky=STICKY_W)

        self._clear_log_btn = ctk.CTkButton(
            header_row,
            text=TEXT_BTN_CLEAR_LOG,
            width=SMALL_BUTTON_WIDTH,
            height=SMALL_BUTTON_HEIGHT,
            corner_radius=SMALL_BUTTON_CORNER_RADIUS,
            fg_color=COLOR_SECONDARY_BTN,
            hover_color=COLOR_SECONDARY_BTN_HOVER,
            text_color=COLOR_TEXT_PRIMARY,
            font=self._font_small,
            command=self._on_clear_log,
        )
        self._clear_log_btn.grid(row=0, column=1, sticky=STICKY_E)

        self._log_box = ctk.CTkTextbox(
            card,
            height=LOG_MIN_HEIGHT,
            corner_radius=LOG_CORNER_RADIUS,
            border_width=INPUT_BORDER_WIDTH,
            border_color=COLOR_BORDER_SUBTLE,
            fg_color=COLOR_BG_LOG,
            text_color=COLOR_TEXT_PRIMARY,
            font=self._font_log,
            wrap=TEXT_WRAP_WORD,
            state=STATE_DISABLED,
        )
        self._log_box.grid(
            row=1,
            column=0,
            sticky=STICKY_NSEW,
            padx=PAD_CARD_X,
            pady=(PAD_ZERO, PAD_CARD_Y),
        )

        for level, tag_name in LOG_LEVEL_TAGS.items():
            self._log_box.tag_config(tag_name, foreground=LOG_LEVEL_COLORS[level])

    # ------------------------------------------------------------------
    # UI Helpers (Main Thread Only)
    # ------------------------------------------------------------------

    def _set_status_badge(self, state: DownloadState) -> None:
        """Update the header status badge text and color styling."""
        label_text, bg_color, text_color = STATUS_BADGE_STYLES[state]
        self._status_badge_frame.configure(fg_color=bg_color)
        self._status_badge_label.configure(text=label_text, text_color=text_color)

    def _set_controls_for_active(self, is_active: bool) -> None:
        """Enable or disable inputs and action buttons based on download activity."""
        input_state = STATE_DISABLED if is_active else STATE_NORMAL
        active_ctrl_state = STATE_NORMAL if is_active else STATE_DISABLED

        self._select_file_btn.configure(state=input_state)
        self._url_entry.configure(state=input_state)
        self._paste_btn.configure(state=input_state)
        self._start_btn.configure(state=input_state)
        self._pause_btn.configure(state=active_ctrl_state)
        self._cancel_btn.configure(state=active_ctrl_state)

    def _set_file_path_display(self, file_path: str) -> None:
        """Update the readonly file path entry safely."""
        self._selected_file_path = file_path
        self._file_entry.configure(state=STATE_NORMAL)
        self._file_entry.delete(ENTRY_START_INDEX, ENTRY_END_INDEX)
        if file_path:
            self._file_entry.insert(ENTRY_START_INDEX, file_path)
        self._file_entry.configure(state=STATE_READONLY)
        self._update_partial_badge(file_path)

    def _update_partial_badge(self, file_path: str) -> None:
        """Show or hide the partial download extension indicator badge."""
        if file_path and has_partial_extension(file_path):
            self._partial_badge_frame.grid(row=0, column=1, sticky=STICKY_E)
        else:
            self._partial_badge_frame.grid_forget()

    def _refresh_file_size_label(self, file_path: str) -> Optional[int]:
        """Read current file size from disk and update the file size label."""
        if not file_path or not os.path.isfile(file_path):
            self._file_size_label.configure(text=TEXT_FILE_SIZE_EMPTY)
            return None

        try:
            size_bytes = os.path.getsize(file_path)
        except OSError as exc:
            self._file_size_label.configure(text=TEXT_FILE_SIZE_EMPTY)
            self._append_log(LogLevel.ERROR, MSG_UI_FILE_READ_FAILED.format(error=str(exc)))
            return None

        self._file_size_label.configure(
            text=TEXT_FILE_SIZE_TEMPLATE.format(
                prefix=TEXT_FILE_SIZE_PREFIX,
                size=format_bytes(size_bytes),
            )
        )
        return size_bytes

    def _reset_metrics_for_file(self, current_size: Optional[int]) -> None:
        """Reset live progress bar and metric cards for a newly selected file."""
        self._progress_bar.configure(progress_color=COLOR_PROGRESS_FILL)
        self._progress_bar.set(PROGRESS_MIN_VALUE)
        self._percent_label.configure(text=TEXT_INITIAL_PERCENT)
        if current_size is not None:
            self._metric_transferred_value.configure(
                text=TEXT_TRANSFERRED_TEMPLATE.format(
                    downloaded=format_bytes(current_size),
                    total=TEXT_UNKNOWN_VALUE,
                )
            )
        else:
            self._metric_transferred_value.configure(text=TEXT_UNKNOWN_VALUE)
        self._metric_speed_value.configure(text=format_speed(ZERO_SPEED))
        self._metric_eta_value.configure(text=TEXT_UNKNOWN_VALUE)

    def _append_log(self, level: LogLevel, message: str) -> None:
        """Append a timestamped, color-coded line to the readonly log textbox."""
        timestamp = datetime.now().strftime(LOG_TIMESTAMP_FORMAT)
        prefix = LOG_LEVEL_PREFIXES[level]
        tag_name = LOG_LEVEL_TAGS[level]
        formatted_line = LOG_LINE_TEMPLATE.format(
            timestamp=timestamp,
            prefix=prefix,
            message=message,
        )

        self._log_box.configure(state=STATE_NORMAL)
        self._log_box.insert(LOG_END_INDEX, formatted_line, tag_name)
        self._log_box.see(LOG_END_INDEX)
        self._log_box.configure(state=STATE_DISABLED)

    def _is_worker_running(self) -> bool:
        """Return True if a background download worker thread is currently active."""
        return self._worker_thread is not None and self._worker_thread.is_alive()

    # ------------------------------------------------------------------
    # User Event Handlers (Main Thread)
    # ------------------------------------------------------------------

    def _on_select_file(self) -> None:
        """Open file picker to choose an incomplete file to resume."""
        selected_path = filedialog.askopenfilename(
            title=FILE_DIALOG_TITLE,
            filetypes=FILE_DIALOG_TYPES,
        )
        if not selected_path:
            return

        self._set_file_path_display(selected_path)
        size_bytes = self._refresh_file_size_label(selected_path)
        self._reset_metrics_for_file(size_bytes)
        self._set_status_badge(DownloadState.IDLE)

        if size_bytes is not None:
            self._append_log(
                LogLevel.INFO,
                MSG_UI_FILE_SELECTED.format(
                    filename=os.path.basename(selected_path),
                    size=format_bytes(size_bytes),
                ),
            )

    def _on_paste_url(self) -> None:
        """Safely read a URL from the system clipboard and insert it into the URL entry."""
        try:
            clipboard_text = self.clipboard_get().strip()
        except tk.TclError:
            self._append_log(LogLevel.WARNING, MSG_UI_CLIPBOARD_EMPTY)
            return

        if not clipboard_text:
            self._append_log(LogLevel.WARNING, MSG_UI_CLIPBOARD_EMPTY)
            return

        self._url_entry.delete(ENTRY_START_INDEX, ENTRY_END_INDEX)
        self._url_entry.insert(ENTRY_START_INDEX, clipboard_text)
        self._append_log(LogLevel.INFO, MSG_UI_CLIPBOARD_PASTED)

    def _on_clear_log(self) -> None:
        """Clear all entries from the log box."""
        self._log_box.configure(state=STATE_NORMAL)
        self._log_box.delete(LOG_START_INDEX, LOG_END_INDEX)
        self._log_box.configure(state=STATE_DISABLED)

    def _on_start_download(self) -> None:
        """Validate inputs and launch the background resumable download worker."""
        if self._is_worker_running():
            return

        file_path = self._selected_file_path
        if not file_path:
            self._append_log(LogLevel.WARNING, MSG_UI_NO_FILE_SELECTED)
            messagebox.showwarning(DIALOG_TITLE_WARNING, MSG_UI_NO_FILE_SELECTED)
            return

        if not os.path.isfile(file_path):
            self._append_log(LogLevel.WARNING, MSG_UI_FILE_MISSING)
            messagebox.showwarning(DIALOG_TITLE_WARNING, MSG_UI_FILE_MISSING)
            return

        url = self._url_entry.get().strip()
        is_valid_url, url_error = validate_url(url)
        if not is_valid_url:
            self._append_log(LogLevel.WARNING, url_error)
            messagebox.showwarning(DIALOG_TITLE_WARNING, url_error)
            return

        self._session_id += 1
        current_session_id = self._session_id

        self._refresh_file_size_label(file_path)
        self._progress_bar.configure(progress_color=COLOR_PROGRESS_FILL)
        self._set_controls_for_active(is_active=True)
        self._set_status_badge(DownloadState.CONNECTING)

        downloader = ResumableDownloader(
            file_path=file_path,
            url=url,
            on_progress=lambda progress, sid=current_session_id: self._enqueue_progress(
                sid, progress
            ),
            on_log=lambda level, message, sid=current_session_id: self._enqueue_log(
                sid, level, message
            ),
            on_state_change=lambda state, sid=current_session_id: self._enqueue_state(
                sid, state
            ),
        )
        self._downloader = downloader
        self._worker_thread = threading.Thread(
            target=self._download_worker,
            args=(current_session_id, downloader, file_path),
            name=WORKER_THREAD_NAME,
            daemon=True,
        )
        self._worker_thread.start()

    def _on_pause_download(self) -> None:
        """Signal the active download worker to pause cleanly."""
        if self._downloader is not None and self._is_worker_running():
            self._downloader.pause()
            self._pause_btn.configure(state=STATE_DISABLED)
            self._append_log(LogLevel.INFO, MSG_UI_PAUSE_REQUESTED)

    def _on_cancel_download(self) -> None:
        """Signal the active download worker to cancel cleanly."""
        if self._downloader is not None and self._is_worker_running():
            self._downloader.cancel()
            self._pause_btn.configure(state=STATE_DISABLED)
            self._cancel_btn.configure(state=STATE_DISABLED)
            self._append_log(LogLevel.WARNING, MSG_UI_CANCEL_REQUESTED)

    def _on_close(self) -> None:
        """Safely pause and flush any running download before closing the window."""
        if self._is_worker_running():
            should_exit = messagebox.askyesno(
                DIALOG_TITLE_EXIT_CONFIRM,
                DIALOG_MSG_EXIT_CONFIRM,
            )
            if not should_exit:
                return

            self._is_closing = True
            if self._downloader is not None:
                self._downloader.pause()
            if self._worker_thread is not None:
                self._worker_thread.join(timeout=WORKER_JOIN_TIMEOUT_SECONDS)
        else:
            self._is_closing = True

        if self._poll_after_id is not None:
            try:
                self.after_cancel(self._poll_after_id)
            except tk.TclError:
                pass
            self._poll_after_id = None

        self.destroy()

    # ------------------------------------------------------------------
    # Background Worker & Thread-Safe Queue Marshalling
    # ------------------------------------------------------------------

    def _download_worker(
        self,
        session_id: int,
        downloader: ResumableDownloader,
        file_path: str,
    ) -> None:
        """Execute ResumableDownloader.run() on a background thread with crash protection."""
        try:
            result = downloader.run()
        except Exception as exc:
            try:
                downloaded_bytes = os.path.getsize(file_path)
            except OSError:
                downloaded_bytes = ZERO_BYTES
            result = DownloadResult(
                state=DownloadState.ERROR,
                message=MSG_UNEXPECTED_WORKER_ERROR.format(error=str(exc)),
                downloaded_bytes=downloaded_bytes,
                total_bytes=None,
                file_path=file_path,
            )
        self._ui_queue.put((session_id, UIEventType.FINISHED, result))

    def _enqueue_progress(self, session_id: int, progress: DownloadProgress) -> None:
        """Marshal progress updates from the worker thread to the UI queue."""
        self._ui_queue.put((session_id, UIEventType.PROGRESS, progress))

    def _enqueue_log(self, session_id: int, level: LogLevel, message: str) -> None:
        """Marshal log events from the worker thread to the UI queue."""
        self._ui_queue.put((session_id, UIEventType.LOG, (level, message)))

    def _enqueue_state(self, session_id: int, state: DownloadState) -> None:
        """Marshal state changes from the worker thread to the UI queue."""
        self._ui_queue.put((session_id, UIEventType.STATE, state))

    def _schedule_queue_poll(self) -> None:
        """Schedule the next UI queue poll on the main Tk event loop."""
        if not self._is_closing:
            self._poll_after_id = self.after(
                UI_QUEUE_POLL_INTERVAL_MS,
                self._process_ui_queue,
            )

    def _process_ui_queue(self) -> None:
        """Drain all pending worker events safely on the main UI thread."""
        if self._is_closing:
            return

        while True:
            try:
                session_id, event_type, payload = self._ui_queue.get_nowait()
            except queue.Empty:
                break

            if session_id != self._session_id:
                continue

            if event_type == UIEventType.PROGRESS:
                self._handle_progress_event(payload)
            elif event_type == UIEventType.LOG:
                level, message = payload
                self._append_log(level, message)
            elif event_type == UIEventType.STATE:
                self._handle_state_event(payload)
            elif event_type == UIEventType.FINISHED:
                self._handle_finished_event(payload)

        self._schedule_queue_poll()

    def _handle_progress_event(self, progress: DownloadProgress) -> None:
        """Update progress bar, percentage, live speed, transferred size, and ETA."""
        normalized_progress = max(
            PROGRESS_MIN_VALUE,
            min(PROGRESS_MAX_VALUE, progress.percentage / PERCENTAGE_DIVISOR),
        )
        self._progress_bar.set(normalized_progress)
        self._percent_label.configure(
            text=TEXT_PERCENT_TEMPLATE.format(value=progress.percentage)
        )

        downloaded_text = format_bytes(progress.downloaded_bytes)
        total_text = (
            format_bytes(progress.total_bytes)
            if progress.total_bytes is not None
            else TEXT_UNKNOWN_VALUE
        )
        self._metric_transferred_value.configure(
            text=TEXT_TRANSFERRED_TEMPLATE.format(
                downloaded=downloaded_text,
                total=total_text,
            )
        )
        self._metric_speed_value.configure(
            text=format_speed(progress.speed_bytes_per_sec)
        )
        self._metric_eta_value.configure(text=format_eta(progress.eta_seconds))

        if progress.downloaded_bytes >= ZERO_BYTES:
            self._file_size_label.configure(
                text=TEXT_FILE_SIZE_TEMPLATE.format(
                    prefix=TEXT_FILE_SIZE_PREFIX,
                    size=downloaded_text,
                )
            )

    def _handle_state_event(self, state: DownloadState) -> None:
        """Update status badge when engine state transitions (controls unlock only on finish)."""
        self._set_status_badge(state)

    def _handle_finished_event(self, result: DownloadResult) -> None:
        """Handle final download outcome, refresh file state, and present user dialogs."""
        self._downloader = None
        self._worker_thread = None
        self._set_status_badge(result.state)
        self._set_controls_for_active(is_active=False)
        self._metric_speed_value.configure(text=format_speed(ZERO_SPEED))
        self._metric_eta_value.configure(text=TEXT_UNKNOWN_VALUE)
        self._refresh_file_size_label(result.file_path)

        if result.state == DownloadState.RESUME_UNSUPPORTED:
            messagebox.showwarning(
                DIALOG_TITLE_RESUME_UNSUPPORTED,
                DIALOG_MSG_RESUME_UNSUPPORTED,
            )
            return

        if result.state == DownloadState.COMPLETED:
            self._progress_bar.configure(progress_color=COLOR_PROGRESS_COMPLETE)
            self._progress_bar.set(PROGRESS_MAX_VALUE)
            self._percent_label.configure(
                text=TEXT_PERCENT_TEMPLATE.format(value=PERCENTAGE_MAX)
            )
            self._handle_completed_file_cleanup(result)
            return

        if result.state == DownloadState.ERROR:
            messagebox.showerror(DIALOG_TITLE_ERROR, result.message)

    def _handle_completed_file_cleanup(self, result: DownloadResult) -> None:
        """Strip temporary extension automatically or prompt the user after completion."""
        if not has_partial_extension(result.file_path):
            messagebox.showinfo(DIALOG_TITLE_COMPLETED, result.message)
            return

        should_rename = bool(self._auto_clean_var.get())
        if not should_rename:
            should_rename = messagebox.askyesno(
                DIALOG_TITLE_RENAME_PROMPT,
                DIALOG_MSG_RENAME_PROMPT.format(
                    current_name=os.path.basename(result.file_path)
                ),
            )

        if not should_rename:
            messagebox.showinfo(DIALOG_TITLE_COMPLETED, result.message)
            return

        success, new_path, rename_message = rename_completed_file(result.file_path)
        if success:
            self._set_file_path_display(new_path)
            self._refresh_file_size_label(new_path)
            self._append_log(LogLevel.SUCCESS, rename_message)
            messagebox.showinfo(
                DIALOG_TITLE_COMPLETED,
                DIALOG_MSG_COMPLETED_WITH_RENAME.format(rename_message=rename_message),
            )
        else:
            self._append_log(LogLevel.WARNING, rename_message)
            messagebox.showwarning(DIALOG_TITLE_WARNING, rename_message)
