"""Tenant-scoped real-time SSE event hub with Last-Event-ID replay buffer."""

import asyncio
import json
from collections import defaultdict, deque
from dataclasses import dataclass
from typing import Any, AsyncIterator


@dataclass(frozen=True)
class CCEvent:
    event_id: int
    organization_id: int
    event_type: str
    payload: dict[str, Any]

    def to_sse(self) -> str:
        return (
            f"id: {self.event_id}\n"
            f"event: {self.event_type}\n"
            f"data: {json.dumps(self.payload, ensure_ascii=False)}\n\n"
        )


class ContactCenterEventHub:
    def __init__(self, max_history_per_org: int = 200):
        self._seq: dict[int, int] = defaultdict(int)
        self._history: dict[int, deque[CCEvent]] = defaultdict(
            lambda: deque(maxlen=max_history_per_org)
        )
        self._subscribers: dict[int, list[asyncio.Queue[CCEvent]]] = defaultdict(list)

    def publish(self, organization_id: int, event_type: str, payload: dict[str, Any]) -> CCEvent:
        self._seq[organization_id] += 1
        evt = CCEvent(
            event_id=self._seq[organization_id],
            organization_id=organization_id,
            event_type=event_type,
            payload=payload,
        )
        self._history[organization_id].append(evt)
        for q in list(self._subscribers[organization_id]):
            q.put_nowait(evt)
        return evt

    def replay_since(self, organization_id: int, last_event_id: int | None) -> list[CCEvent]:
        if last_event_id is None:
            return []
        return [e for e in self._history[organization_id] if e.event_id > last_event_id]

    async def subscribe(
        self, organization_id: int, *, last_event_id: int | None = None
    ) -> AsyncIterator[str]:
        for missed in self.replay_since(organization_id, last_event_id):
            yield missed.to_sse()
        queue: asyncio.Queue[CCEvent] = asyncio.Queue()
        self._subscribers[organization_id].append(queue)
        try:
            while True:
                try:
                    evt = await asyncio.wait_for(queue.get(), timeout=15.0)
                    yield evt.to_sse()
                except TimeoutError:
                    yield ": heartbeat\n\n"
        finally:
            if queue in self._subscribers[organization_id]:
                self._subscribers[organization_id].remove(queue)


cc_event_hub = ContactCenterEventHub()
