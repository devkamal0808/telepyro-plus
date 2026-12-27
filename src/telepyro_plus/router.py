"""Declarative callback router with owner locks, cooldowns, and TokenStore integration."""
from __future__ import annotations

from dataclasses import dataclass
import inspect
import re
import time
from typing import Any, Awaitable, Callable

from pyrogram import enums, filters, types
from pyrogram.handlers import CallbackQueryHandler

from .builders import Style
from .ui import CallbackStore

HandlerFn = Callable[..., Awaitable[Any]]


@dataclass
class CallbackContext:
    """Context passed to `@router.action(...)` handlers."""

    client: Any
    query: types.CallbackQuery
    action: str
    data: Any
    user_id: int | None
    chat_id: int | None
    message_id: int | None

    async def answer(self, text: str | None = None, *, show_alert: bool = False) -> Any:
        return await self.query.answer(text, show_alert=show_alert)


@dataclass
class _RouteSpec:
    handler: HandlerFn
    owner_only: bool
    cooldown: float
    auto_answer: bool


class Router:
    """Decorator-based callback router powered by `CallbackStore`."""

    def __init__(
        self,
        *,
        store: CallbackStore | None = None,
        prefix: str = "rt:",
        default_ttl: float | None = 3600.0,
        default_cooldown: float = 0.0,
        default_owner_only: bool = False,
    ) -> None:
        self.store = store or CallbackStore(prefix=prefix, default_ttl=default_ttl)
        self.prefix = self.store.prefix
        self.default_cooldown = default_cooldown
        self.default_owner_only = default_owner_only
        self._routes: dict[str, _RouteSpec] = {}
        self._last_tap: dict[tuple[str, int], float] = {}

    def action(
        self,
        name: str,
        *,
        owner_only: bool | None = None,
        cooldown: float | None = None,
        auto_answer: bool = False,
    ) -> Callable[[HandlerFn], HandlerFn]:
        """Decorator binding an async handler to a logical callback action name."""
        def decorator(fn: HandlerFn) -> HandlerFn:
            self._routes[name] = _RouteSpec(
                handler=fn,
                owner_only=self.default_owner_only if owner_only is None else owner_only,
                cooldown=self.default_cooldown if cooldown is None else cooldown,
                auto_answer=auto_answer,
            )
            return fn

        return decorator

    def btn(
        self,
        label,
        action_name: str,
        data: Any = None,
        *,
        owner_id: int | None = None,
        ttl: float | None = None,
        style: enums.ButtonStyle = Style.DEFAULT,
    ) -> types.RichMessageButton:
        """Create a button backed by this router's `CallbackStore`."""
        return self.store.button(label, action_name, data, owner_id=owner_id, ttl=ttl, style=style)

    async def dispatch(self, client, cq: types.CallbackQuery) -> bool:
        """Route an incoming `CallbackQuery` to its registered action handler."""
        uid = cq.from_user.id if cq.from_user else None
        try:
            entry = self.store.resolve(cq, user_id=uid)
        except PermissionError:
            await cq.answer("Only the requester can use this button.", show_alert=True)
            return False

        if entry is None:
            await cq.answer("This button has expired.", show_alert=True)
            return False

        spec = self._routes.get(entry.action)
        if spec is None:
            await cq.answer("Action not registered.", show_alert=True)
            return False

        if spec.owner_only and entry.owner_id is not None and uid != entry.owner_id:
            await cq.answer("Only the requester can use this button.", show_alert=True)
            return False

        if spec.cooldown > 0 and uid is not None:
            now = time.monotonic()
            key = (entry.action, uid)
            prev = self._last_tap.get(key, 0.0)
            if (now - prev) < spec.cooldown:
                await cq.answer("Please wait a moment before tapping again.")
                return False
            self._last_tap[key] = now

        msg = cq.message
        ctx = CallbackContext(
            client=client,
            query=cq,
            action=entry.action,
            data=entry.data,
            user_id=uid,
            chat_id=msg.chat.id if msg and msg.chat else None,
            message_id=msg.id if msg else None,
        )
        if spec.auto_answer:
            await cq.answer()

        param_count = len(inspect.signature(spec.handler).parameters)
        if param_count == 1:
            await spec.handler(ctx)
        else:
            await spec.handler(client, cq, entry.data)
        return True

    def attach(self, app, *, group: int = 0) -> CallbackQueryHandler:
        """Register this router onto a Kurigram `Client`."""
        pattern = re.compile(rf"^{re.escape(self.prefix)}")

        async def _handler(client, cq):
            await self.dispatch(client, cq)

        handler = CallbackQueryHandler(_handler, filters.regex(pattern))
        app.add_handler(handler, group=group)
        return handler
