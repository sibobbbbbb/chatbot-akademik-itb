"""SSE consumer utilities for test assertions."""
import json
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class SSEResult:
    sources: List[dict] = field(default_factory=list)
    tokens: List[str] = field(default_factory=list)
    full_text: str = ""
    done: bool = False
    events_order: List[str] = field(default_factory=list)
    first_event_type: Optional[str] = None


async def consume_sse_stream(response) -> SSEResult:
    """Read entire SSE stream until the response body is exhausted."""
    result = SSEResult()
    current_event: Optional[str] = None

    async for line in response.aiter_lines():
        line = line.strip()
        if line.startswith("event:"):
            current_event = line[6:].strip()
        elif line.startswith("data:") and current_event:
            data_str = line[5:].strip()
            result.events_order.append(current_event)
            if result.first_event_type is None:
                result.first_event_type = current_event

            if current_event == "sources":
                try:
                    result.sources = json.loads(data_str)
                except (json.JSONDecodeError, ValueError):
                    pass
            elif current_event == "token":
                try:
                    result.tokens.append(json.loads(data_str))
                except (json.JSONDecodeError, ValueError):
                    result.tokens.append(data_str)
            elif current_event == "done":
                result.done = True

            current_event = None

    result.full_text = "".join(result.tokens)
    return result


async def consume_sse_partial(response, stop_after: str) -> SSEResult:
    """Read SSE stream and stop after the first occurrence of the given event type."""
    result = SSEResult()
    current_event: Optional[str] = None

    async for line in response.aiter_lines():
        line = line.strip()
        if line.startswith("event:"):
            current_event = line[6:].strip()
        elif line.startswith("data:") and current_event:
            data_str = line[5:].strip()
            result.events_order.append(current_event)
            if result.first_event_type is None:
                result.first_event_type = current_event

            if current_event == "sources":
                try:
                    result.sources = json.loads(data_str)
                except (json.JSONDecodeError, ValueError):
                    pass
            elif current_event == "token":
                try:
                    result.tokens.append(json.loads(data_str))
                except (json.JSONDecodeError, ValueError):
                    result.tokens.append(data_str)
            elif current_event == "done":
                result.done = True

            hit_type = current_event
            current_event = None

            if hit_type == stop_after:
                result.full_text = "".join(result.tokens)
                return result

    result.full_text = "".join(result.tokens)
    return result
