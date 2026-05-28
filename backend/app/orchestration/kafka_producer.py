"""Kafka producer for pipeline event streaming."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

import structlog
from aiokafka import AIOKafkaProducer

from app.config import settings

log = structlog.get_logger(__name__)


class KafkaProducer:
    """Async Kafka producer for publishing pipeline lifecycle events."""

    def __init__(self) -> None:
        self._producer: AIOKafkaProducer | None = None

    async def _get_producer(self) -> AIOKafkaProducer:
        if self._producer is None:
            self._producer = AIOKafkaProducer(
                bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS,
                value_serializer=lambda v: json.dumps(v, default=str).encode("utf-8"),
                key_serializer=lambda k: k.encode("utf-8") if k else None,
                compression_type="gzip",
                acks="all",
                enable_idempotence=True,
            )
            await self._producer.start()
        return self._producer

    async def publish(
        self, topic: str, payload: dict[str, Any], key: str | None = None
    ) -> None:
        """Publish a message to a Kafka topic."""
        payload.setdefault("published_at", datetime.now(timezone.utc).isoformat())
        try:
            producer = await self._get_producer()
            await producer.send_and_wait(topic, value=payload, key=key)
            log.debug("kafka_message_published", topic=topic, key=key)
        except Exception as exc:
            # Non-critical: log but don't fail the request
            log.error("kafka_publish_failed", topic=topic, key=key, error=str(exc))

    async def publish_to_dlq(
        self, original_topic: str, payload: dict[str, Any], error: str
    ) -> None:
        """Route failed messages to the dead-letter queue."""
        dlq_payload = {
            "original_topic": original_topic,
            "original_payload": payload,
            "error": error,
            "dlq_timestamp": datetime.now(timezone.utc).isoformat(),
        }
        await self.publish(settings.KAFKA_TOPIC_DLQ, dlq_payload)

    async def close(self) -> None:
        if self._producer:
            await self._producer.stop()
            self._producer = None
