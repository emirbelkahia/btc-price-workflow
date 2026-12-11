import uuid

import mistralai.workflows as workflows
import pytest
from mistralai.workflows.testing import create_test_worker

from worker.btc_price import BtcPriceWorkflow, RunInput

TRIGGER_PAYLOAD = {
    "method": "POST",
    "path": "/",
    "headers": {"content-type": "application/json"},
    "query_params": {},
    "body": {"source": "terminal"},
    "raw_body": '{"source":"terminal"}',
}


@workflows.activity(name="fetch_btc_snapshot")
async def fake_fetch_btc_snapshot() -> dict:
    # Candles: [time, low, high, open, close, volume], newest first; index 1 closed green.
    return {"price": "100000.00", "candles": [[2, 0, 0, 0, 0, 0], [1, 0, 0, 90000, 95000, 0]]}


def test_input_accepts_api_and_trigger_payloads():
    assert RunInput.model_validate({}) == RunInput()
    assert RunInput.model_validate(TRIGGER_PAYLOAD) == RunInput()


@pytest.mark.asyncio
@pytest.mark.parametrize("payload", [{}, TRIGGER_PAYLOAD], ids=["api", "trigger"])
async def test_workflow_runs_with_payload(temporal_env, payload):
    async with create_test_worker(
        temporal_env,
        workflows=[BtcPriceWorkflow],
        activities=[fake_fetch_btc_snapshot],
        workflow_failure_exception_types=[Exception],
    ) as worker:
        result = await temporal_env.client.execute_workflow(
            "btc-price-now-usd-workflow",
            payload,
            id=str(uuid.uuid4()),
            task_queue=worker.task_queue,
        )

    assert result["content"][0]["text"] == "100000.00\nto the moon"
    assert not result.get("isError")
