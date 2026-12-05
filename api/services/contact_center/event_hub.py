"""Tenant-scoped real-time SSE event hub backed by Redis Streams + Pub/Sub with in-memory fallback."""

import asyncio
from collections import defaultdict, deque
from dataclasses import dataclass
import json
import os
from typing import Any, AsyncIterator

from loguru import logger


@dataclass(frozen=True)
class CCEvent:
    event_id: int | str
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
        self._max_history = max_history_per_org
        self._seq: dict[int, int] = defaultdict(int)
        self._history: dict[int, deque[CCEvent]] = defaultdict(
            lambda: deque(maxlen=max_history_per_org)
        )
        self._subscribers: dict[int, list[asyncio.Queue[CCEvent]]] = defaultdict(list)

    @staticmethod
    def _stream_key(organization_id: int) -> str:
        return f"callpilot:cc:events:{organization_id}"

    @staticmethod
    def _pubsub_channel(organization_id: int) -> str:
        return f"callpilot:cc:pubsub:{organization_id}"

    async def _publish_redis(self, evt: CCEvent) -> None:
        redis_url = os.getenv("REDIS_URL")
        if not redis_url:
            return
        try:
            import redis.asyncio as aioredis

            rc = aioredis.from_url(redis_url, socket_connect_timeout=1, socket_timeout=1)
            encoded = json.dumps(
                {
                    "event_id": evt.event_id,
                    "organization_id": evt.organization_id,
                    "event_type": evt.event_type,
                    "payload": evt.payload,
                },
                ensure_ascii=False,
            )
            await rc.xadd(
                self._stream_key(evt.organization_id),
                {"data": encoded},
                maxlen=self._max_history,
                approximate=True,
            )
            await rc.publish(self._pubsub_channel(evt.organization_id), encoded)
            await rc.aclose()
        except Exception as exc:
            logger.debug("Redis SSE fanout unavailable, using local hub: {}", exc)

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
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(self._publish_redis(evt))
        except RuntimeError:
            pass
        return evt

    def replay_since(self, organization_id: int, last_event_id: int | None) -> list[CCEvent]:
        if last_event_id is None:
            return []
        return [
            e
            for e in self._history[organization_id]
            if isinstance(e.event_id, int) and e.event_id > last_event_id
        ]

    async def _replay_redis_since(
        self, organization_id: int, last_event_id: int | str | None
    ) -> list[CCEvent]:
        redis_url = os.getenv("REDIS_URL")
        if not redis_url or last_event_id is None:
            return []
        try:
            import redis.asyncio as aioredis

            rc = aioredis.from_url(redis_url, socket_connect_timeout=1, socket_timeout=1)
            entries = await rc.xrange(self._stream_key(organization_id), min="-", max="+")
            await rc.aclose()
            out: list[CCEvent] = []
            for _sid, fields in entries:
                raw = fields.get(b"data") or fields.get("data")
                if not raw:
                    continue
                parsed = json.loads(raw.decode("utf-8") if isinstance(raw, bytes) else raw)
                eid = parsed.get("event_id")
                if isinstance(eid, int) and isinstance(last_event_id, int) and eid > last_event_id:
                    out.append(
                        CCEvent(
                            event_id=eid,
                            organization_id=organization_id,
                            event_type=parsed["event_type"],
                            payload=parsed["payload"],
                        )
                    )
            return out
        except Exception:
            return []

    async def subscribe(
        self, organization_id: int, *, last_event_id: int | None = None
    ) -> AsyncIterator[str]:
        replayed = await self._replay_redis_since(organization_id, last_event_id)
        if not replayed:
            replayed = self.replay_since(organization_id, last_event_id)
        for missed in replayed:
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
