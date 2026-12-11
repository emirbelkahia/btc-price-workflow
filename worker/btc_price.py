import asyncio

import mistralai.workflows as workflows
import mistralai.workflows.plugins.mistralai as workflows_mistralai
from pydantic import BaseModel, ConfigDict

# Implements the Studio prompt "btc-price-now-usd":
# BTC price on Coinbase in USD, no intro, plus a second line based on
# the latest completed 1D candle color ("to the moon" / "bears are out bro").


@workflows.activity()
async def fetch_btc_snapshot() -> dict:
    # Network calls must live in an activity, not in the workflow sandbox.
    import httpx

    async with httpx.AsyncClient(timeout=15) as client:
        ticker = (await client.get("https://api.exchange.coinbase.com/products/BTC-USD/ticker")).json()
        candles = (
            await client.get(
                "https://api.exchange.coinbase.com/products/BTC-USD/candles",
                params={"granularity": 86400},
            )
        ).json()

    return {"price": ticker["price"], "candles": candles}


class RunInput(BaseModel):
    # A webhook trigger sends the whole HTTP request (method, headers, body...) as input,
    # while chat and API runs send {}. Ignoring unknown fields accepts both.
    model_config = ConfigDict(extra="ignore")


@workflows.workflow.define(name="btc-price-now-usd-workflow")
class BtcPriceWorkflow:
    @workflows.workflow.entrypoint
    async def run(self, params: RunInput) -> workflows_mistralai.ChatAssistantWorkflowOutput:
        try:
            snapshot = await fetch_btc_snapshot()
            price = snapshot["price"]
            # Coinbase candles: [time, low, high, open, close, volume], newest first.
            # Index 0 is the in-progress candle; index 1 is the latest completed 1D candle.
            latest = snapshot["candles"][1]
            open_, close = latest[3], latest[4]
            mood = "to the moon" if close >= open_ else "bears are out bro"

            return workflows_mistralai.ChatAssistantWorkflowOutput(
                content=[workflows_mistralai.TextOutput(text=f"{price}\n{mood}")]
            )
        except Exception as e:
            return workflows_mistralai.ChatAssistantWorkflowOutput(
                content=[workflows_mistralai.TextOutput(text=f"Failed to fetch BTC price: {e}")],
                isError=True,
            )


def main() -> None:
    asyncio.run(workflows.run_worker([BtcPriceWorkflow]))


if __name__ == "__main__":
    main()
