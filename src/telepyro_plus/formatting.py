"""High-level typography, inline formatting, and structured text layout helpers."""
from __future__ import annotations

from datetime import datetime, timedelta
import difflib
from typing import Any, Mapping, Sequence

from pyrogram import types

from .builders import (
    RichTextArg,
    bold,
    code,
    date_time,
    italic,
    link,
    marked,
    para,
    preformatted,
    spoiler,
    strike,
)

_SMALL_CAPS_MAP = str.maketrans(
    "abcdefghijklmnopqrstuvwxyz",
    "ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀꜱᴛᴜᴠᴡxʏᴢ",
)

_BADGE_ICONS = {
    "ok": "🟢",
    "success": "🟢",
    "live": "🟢",
    "warn": "🟡",
    "pending": "🟡",
    "beta": "🟡",
    "err": "🔴",
    "danger": "🔴",
    "locked": "🔴",
    "info": "🔵",
    "pro": "💎",
}


def small_caps(text: str) -> str:
    """Convert ASCII letters to aesthetic Unicode small caps (`Panel` -> `ᴘᴀɴᴇʟ`)."""
    return text.lower().translate(_SMALL_CAPS_MAP)


def badge(label: str, kind: str = "info", *, icon: str | None = None, style: str = "bold") -> list:
    """Render a compact semantic status chip (e.g. `🟢 LIVE` or `💎 PRO`)."""
    em = icon if icon is not None else _BADGE_ICONS.get(kind.lower(), "🔹")
    return [f"{em} ", *pill(label, style=style)]


def pill(text: str, *, icon: str = "", style: str = "marked") -> list:
    """Highlight an inline tag/chip using `marked`, `code`, `bold`, or `italic`."""
    content = f"{icon} {text}" if icon else text
    if style == "code":
        return [code(content)]
    if style == "bold":
        return [bold(content)]
    if style == "italic":
        return [italic(content)]
    return [marked(content)]


def price(
    amount: int | float | str,
    old_amount: int | float | str | None = None,
    *,
    currency: str = "₹",
) -> list:
    """Format a price with optional crossed-out original amount (`**₹199** ~~₹499~~`)."""
    parts: list[Any] = [bold(f"{currency}{amount}")]
    if old_amount is not None:
        parts.extend([" ", strike(f"{currency}{old_amount}")])
    return parts


def kbd(*keys: str, sep: str = " + ") -> list:
    """Render keyboard shortcuts as inline `code` chips (`Ctrl` + `K`)."""
    parts: list[Any] = []
    for idx, key in enumerate(keys):
        if idx > 0:
            parts.append(sep)
        parts.append(code(key))
    return parts


def secret(value: str, *, label: str | None = None) -> list:
    """Wrap sensitive values in a tap-to-reveal spoiler (`API Key: ||sk-...||`)."""
    hidden = spoiler(value)
    if label:
        return [bold(f"{label}: "), hidden]
    return [hidden]


def countdown(dt: datetime | timedelta, *, prefix: str = "", fallback_text: str | None = None) -> list:
    """Live-updating relative Telegram timer (`date_time` with `fmt='r'`)."""
    label = fallback_text or ("upcoming" if isinstance(dt, datetime) else "soon")
    node = date_time(label, dt, fmt="r")
    return [prefix, node] if prefix else [node]


def timestamp(dt: datetime | timedelta, *, fmt: str = "wDt", fallback_text: str | None = None) -> types.RichTextDateTime:
    """Localized formatted date/time entity (`wDt`, `dt`, `D`, etc.)."""
    label = fallback_text or (dt.strftime("%Y-%m-%d %H:%M") if isinstance(dt, datetime) else "scheduled")
    return date_time(label, dt, fmt=fmt)


def mention_id(name: RichTextArg, user_id: int) -> types.RichTextUrl:
    """Mention any user by numeric `user_id` (`tg://user?id=...`) without a `User` object."""
    return link(name, f"tg://user?id={int(user_id)}")


def msg_link(label: RichTextArg, chat_id: int | str, message_id: int | None = None) -> types.RichTextUrl:
    """Build a clickable `https://t.me/...` deep link for a chat, channel, or message."""
    if isinstance(chat_id, str) and not chat_id.lstrip("-").isdigit():
        slug = chat_id.lstrip("@")
        url = f"https://t.me/{slug}/{message_id}" if message_id is not None else f"https://t.me/{slug}"
        return link(label, url)

    raw_id = str(chat_id)
    internal_id = raw_id[4:] if raw_id.startswith("-100") else raw_id.lstrip("-")
    url = f"https://t.me/c/{internal_id}/{message_id}" if message_id is not None else f"https://t.me/c/{internal_id}"
    return link(label, url)


def breadcrumbs(*items: RichTextArg, sep: str = " › ") -> types.InputRichBlockParagraph:
    """Render a navigation breadcrumb bar highlighting the current (last) crumb."""
    if not items:
        return para("")
    parts: list[Any] = []
    last_idx = len(items) - 1
    for idx, item in enumerate(items):
        if idx > 0:
            parts.append(sep)
        parts.append(bold(item) if idx == last_idx else item)
    return para(*parts)


def rating(
    score: float,
    *,
    max_score: int = 5,
    filled: str = "★",
    empty: str = "☆",
    show_score: bool = True,
) -> list:
    """Render a visual star/dot rating (`★★★★☆ 4.0/5`)."""
    clamped = max(0.0, min(float(max_score), float(score)))
    full = round(clamped)
    stars = filled * full + empty * max(0, max_score - full)
    if not show_score:
        return [stars]
    formatted = f"{int(clamped)}" if clamped.is_integer() else f"{clamped:.1f}"
    return [stars, " ", code(f"{formatted}/{max_score}")]


def meter(
    label: str,
    percent: float,
    *,
    width: int = 10,
    filled_char: str = "█",
    empty_char: str = "░",
) -> types.InputRichBlockParagraph:
    """Render a compact inline progress/usage meter (`CPU [██████░░░░] 60%`)."""
    pct = max(0.0, min(100.0, float(percent)))
    filled = round((pct / 100.0) * width)
    bar = filled_char * filled + empty_char * (width - filled)
    return para(bold(f"{label} "), code(f"[{bar}]"), f" {round(pct)}%")


def timeline(
    steps: Sequence[tuple[str, str] | tuple[str, str, str]],
) -> types.InputRichBlockParagraph:
    """Render a vertical milestone timeline inside a rich paragraph.

    Each step is `(title, detail)` or `(status, title, detail)` where `status`
    may be `'done'`, `'active'`, `'pending'`, `'error'`, or a custom icon.
    """
    status_map = {"done": "✅", "active": "⏳", "pending": "○", "error": "❌"}
    parts: list[Any] = []
    for idx, step in enumerate(steps):
        if len(step) == 2:
            raw_status, title, detail = "done", step[0], step[1]
        else:
            raw_status, title, detail = step[0], step[1], step[2]
        marker = status_map.get(raw_status.lower(), raw_status)
        if idx > 0:
            parts.append("\n│\n")
        parts.extend([f"{marker} ", bold(title)])
        if detail:
            parts.extend(["\n│   ", italic(detail)])
    return para(*parts)


def _render_tree_lines(node: Any, prefix: str = "") -> list[str]:
    lines: list[str] = []
    if isinstance(node, Mapping):
        entries = list(node.items())
        for idx, (name, child) in enumerate(entries):
            is_last = idx == len(entries) - 1
            branch = "└── " if is_last else "├── "
            ext = "    " if is_last else "│   "
            lines.append(f"{prefix}{branch}{name}")
            if child is not None:
                lines.extend(_render_tree_lines(child, prefix + ext))
    elif isinstance(node, (list, tuple)):
        for idx, item in enumerate(node):
            is_last = idx == len(node) - 1
            branch = "└── " if is_last else "├── "
            ext = "    " if is_last else "│   "
            if isinstance(item, (Mapping, list, tuple)):
                lines.extend(_render_tree_lines(item, prefix + ext))
            else:
                lines.append(f"{prefix}{branch}{item}")
    return lines


def tree(
    data: Mapping[str, Any] | Sequence[Any],
    *,
    root: str | None = None,
) -> types.InputRichBlockPreformatted:
    """Render a clean hierarchical tree inside a monospace `preformatted` block."""
    lines = [root] if root else []
    lines.extend(_render_tree_lines(data))
    return preformatted("\n".join(lines), language="text")


def diff_block(
    before: str,
    after: str,
    *,
    fromfile: str = "before",
    tofile: str = "after",
) -> types.InputRichBlockPreformatted:
    """Render a syntax-highlighted unified diff block (`language='diff'`)."""
    diff_lines = list(
        difflib.unified_diff(
            before.splitlines(),
            after.splitlines(),
            fromfile=fromfile,
            tofile=tofile,
            lineterm="",
        )
    )
    body = "\n".join(diff_lines) if diff_lines else "(no differences)"
    return preformatted(body, language="diff")
