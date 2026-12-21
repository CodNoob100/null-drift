import json
from unittest.mock import AsyncMock

import httpx
import pytest

from nulldrift_agents import NullDriftLangGraphStore

NAMESPACE = ("test", "langgraph")
KEY = "memory_key"
VALUE = {"state": "Active"}


@pytest.fixture
def store():
    instance = NullDriftLangGraphStore(gateway_url="http://gateway.test")
    instance.client = AsyncMock(spec=httpx.AsyncClient)
    return instance


def _response(status_code, payload=None):
    request = httpx.Request("GET", "http://gateway.test/recall")
    return httpx.Response(status_code, json=payload or {}, request=request)


@pytest.mark.asyncio
async def test_aput_and_aget_success(store):
    store.client.post.return_value = _response(200)
    store.client.get.return_value = _response(
        200,
        {"recovered_text": json.dumps({"key": KEY, "value": VALUE})},
    )

    await store.aput(NAMESPACE, KEY, VALUE)

    assert await store.aget(NAMESPACE, KEY) == VALUE


@pytest.mark.parametrize("status_code", [404, 503])
@pytest.mark.asyncio
async def test_http_error_statuses_are_logged(store, caplog, status_code):
    store.client.post.return_value = _response(status_code)
    store.client.get.return_value = _response(status_code)

    await store.aput(NAMESPACE, KEY, VALUE)

    assert "async put failed" in caplog.text
    assert await store.aget(NAMESPACE, KEY) is None
    assert "async get failed" in caplog.text


@pytest.mark.asyncio
async def test_network_errors_are_logged(store, caplog):
    error = httpx.ConnectError("connection refused")
    store.client.post.side_effect = error
    store.client.get.side_effect = error

    await store.aput(NAMESPACE, KEY, VALUE)

    assert "async put failed" in caplog.text
    assert await store.aget(NAMESPACE, KEY) is None
    assert "async get failed" in caplog.text
