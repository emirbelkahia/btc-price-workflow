import asyncio

import httpx

import mistralai.workflows as workflows
import mistralai.workflows.plugins.mistralai as workflows_mistralai

COINBASE_API = "https://api.exchange.coinbase.com"

# Implements the Studio prompt "btc-price-now-usd":
# BTC price on Coinbase in USD, no intro, plus a second line based on
# the latest completed 1D candle color ("to the moon" / "bears are out bro").
@workflows.workflow.define(name="btc-price-now-usd-workflow")
class BtcPriceWorkflow:
    @workflows.workflow.entrypoint
    async def run(self) -> workflows_mistralai.ChatAssistantWorkflowOutput:
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                ticker = (await client.get(f"{COINBASE_API}/products/BTC-USD/ticker")).json()
                candles = (
                    await client.get(
                        f"{COINBASE_API}/products/BTC-USD/candles",
                        params={"granularity": 86400},
                    )
                ).json()

            price = ticker["price"]
            # Coinbase candles: [time, low, high, open, close, volume], newest first.
            # Index 0 is the in-progress candle; index 1 is the latest completed 1D candle.
            latest = candles[1]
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
