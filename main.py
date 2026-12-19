"""Entry point for the ResumeFlow desktop application."""

from __future__ import annotations

import os
import sys


def _ensure_project_root_on_path() -> None:
    """Ensure the project root is importable both in source and frozen PyInstaller builds."""
    if getattr(sys, "frozen", False):
        return
    project_root = os.path.dirname(os.path.abspath(__file__))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)


def main() -> None:
    """Instantiate and run the ResumeFlow CustomTkinter application."""
    _ensure_project_root_on_path()
    from src.ui.app import ResumeFlowApp

    app = ResumeFlowApp()
    app.mainloop()


if __name__ == "__main__":
    main()
