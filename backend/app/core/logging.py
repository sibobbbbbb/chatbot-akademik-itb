"""
Centralised logging configuration for the backend.

Format:  HH:MM:SS | LEVEL    | module               | message
Colors:  Applied only when stdout is a real terminal (ANSI escape codes).
"""
import logging
import sys

_RESET = "\033[0m"
_LEVEL_COLORS: dict[str, str] = {
    "DEBUG":    "\033[36m",   # cyan
    "INFO":     "\033[32m",   # green
    "WARNING":  "\033[33m",   # yellow
    "ERROR":    "\033[31m",   # red
    "CRITICAL": "\033[35m",   # magenta
}


class _ColourFormatter(logging.Formatter):
    _use_color: bool = sys.stdout.isatty()

    def format(self, record: logging.LogRecord) -> str:  # noqa: A003
        module = record.name.rsplit(".", 1)[-1]
        time_str = self.formatTime(record, "%H:%M:%S")
        level = record.levelname

        msg = record.getMessage()
        text = f"{time_str} | {level:<8} | {module:<22} | {msg}"

        if record.exc_info:
            text += "\n" + self.formatException(record.exc_info)

        if self._use_color:
            color = _LEVEL_COLORS.get(level, "")
            return f"{color}{text}{_RESET}"
        return text


def setup_logging(level: int = logging.INFO) -> None:
    """
    Configure the root logger with a single ColourFormatter stream handler.
    Call once at application startup (app/main.py).
    """
    root = logging.getLogger()
    root.setLevel(level)

    # Avoid duplicate handlers on uvicorn --reload
    root.handlers.clear()

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(_ColourFormatter())
    root.addHandler(handler)

    # Silence chatty third-party loggers
    for noisy in (
        "sqlalchemy.engine",
        "sqlalchemy.pool",
        "sqlalchemy.dialects",
        "uvicorn.access",
        "httpx",
        "httpcore",
        "multipart",
    ):
        logging.getLogger(noisy).setLevel(logging.WARNING)
