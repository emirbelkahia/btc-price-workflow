# btc-price-workflow

Conversational Mistral workflow implementing the Studio prompt `btc-price-now-usd`.

Returns the current BTC price on Coinbase (USD) with no intro, plus a second line
based on the latest completed 1D candle color: "to the moon" (green) or
"bears are out bro" (red).

Deployed as a Mistral managed workflow; surfaces in Vibe Work via the + menu.
