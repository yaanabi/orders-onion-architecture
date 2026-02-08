from typing import Any, Protocol


class EventBusPublisher(Protocol):
    async def publish(
        self,
        event_type: str,
        payload: dict[str, Any],
        message_id: str | None = None,
    ) -> None: ...
