"""Text helpers prepared for future Telegram HTML messages."""

from html import escape


def escape_telegram_html(value: str | None) -> str:
    """Escape user-controlled text before it is interpolated into HTML."""
    if value is None:
        return ""
    return escape(value, quote=True)
