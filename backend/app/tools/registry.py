import asyncio
import json
from collections import OrderedDict
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from time import monotonic
from typing import Awaitable, Callable

import httpx
from pydantic import BaseModel, ValidationError

from .models import ToolRequest


class ToolFailure(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    input_schema: type[BaseModel]
    output_schema: type[BaseModel]
    timeout: float
    source: str
    run: Callable[[BaseModel], Awaitable[BaseModel]]
    ttl: float = 0
    cache_if: Callable[[BaseModel], bool] | None = None


@dataclass(frozen=True)
class ToolResult:
    value: BaseModel
    retrieved_at: datetime
    cached: bool = False


class ToolRegistry:
    def __init__(self, tools: list[Tool], *, clock=monotonic):
        self.tools = {tool.name: tool for tool in tools}
        self.clock = clock
        self.cache: OrderedDict[tuple[str, str], tuple[float, ToolResult]] = OrderedDict()
        self.in_flight: dict[tuple[str, str], asyncio.Task] = {}
        self.slots = asyncio.Semaphore(4)

    def describe(self) -> list[dict]:
        return [
            {"name": tool.name, "description": tool.description, "source": tool.source,
             "timeout_seconds": tool.timeout, "input_schema": tool.input_schema.model_json_schema(),
             "output_schema": tool.output_schema.model_json_schema()}
            for tool in self.tools.values()
        ]

    async def call(self, request: ToolRequest | dict) -> ToolResult:
        try:
            request = ToolRequest.model_validate(request)
            tool = self.tools[request.name]
            arguments = tool.input_schema.model_validate(request.arguments)
        except (KeyError, ValidationError) as exc:
            raise ToolFailure("invalid_tool") from exc
        key = tool.name, json.dumps(arguments.model_dump(mode="json"), sort_keys=True)
        previous = self.cache.get(key)
        if previous and previous[0] > self.clock():
            self.cache.move_to_end(key)
            return replace(previous[1], cached=True)
        if previous:
            self.cache.pop(key, None)
        existing = self.in_flight.get(key)
        if existing:
            return replace(await asyncio.shield(existing), cached=True)
        if len(self.in_flight) >= 12:
            raise ToolFailure("busy")
        task = asyncio.create_task(self._execute(tool, arguments, key))
        self.in_flight[key] = task
        task.add_done_callback(lambda done: None if done.cancelled() else done.exception())
        return await asyncio.shield(task)

    async def _execute(self, tool, arguments, key):
        try:
            async with asyncio.timeout(tool.timeout):
                async with self.slots:
                    value = tool.output_schema.model_validate(await tool.run(arguments))
            result = ToolResult(value, datetime.now(timezone.utc))
            if tool.ttl and (tool.cache_if is None or tool.cache_if(value)):
                self.cache[key] = self.clock() + tool.ttl, result
                while len(self.cache) > 192:
                    self.cache.popitem(last=False)
            return result
        except (TimeoutError, httpx.TimeoutException) as exc:
            raise ToolFailure("timeout") from exc
        except (httpx.HTTPError, OSError) as exc:
            raise ToolFailure("unavailable") from exc
        except (ValidationError, ValueError, TypeError, KeyError) as exc:
            raise ToolFailure("invalid_response") from exc
        finally:
            self.in_flight.pop(key, None)

    async def close(self):
        tasks = list(self.in_flight.values())
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
