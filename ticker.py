"""
crypto-ticker — live crypto prices in your terminal.

Usage:
    python ticker.py                # default watchlist
    python ticker.py btc eth sol    # custom coins
    python ticker.py --once         # print once and exit (no live refresh)
"""

import argparse
import sys
import time
from datetime import datetime

try:
    import httpx
    from rich.console import Console
    from rich.live import Live
    from rich.table import Table
    from rich.text import Text
except ImportError:
    print("Missing dependencies. Run: pip install httpx rich")
    sys.exit(1)

console = Console()

DEFAULT_COINS = ["bitcoin", "ethereum", "solana", "litecoin", "dogecoin", "ripple"]
API = "https://api.coingecko.com/api/v3/simple/price"

# Common shorthand → coingecko id
ALIAS = {
    "btc": "bitcoin",    "eth": "ethereum",   "sol": "solana",
    "ltc": "litecoin",   "doge": "dogecoin",  "xrp": "ripple",
    "ada": "cardano",    "dot": "polkadot",   "link": "chainlink",
    "matic": "matic-network", "bnb": "binancecoin", "usdt": "tether",
    "usdc": "usd-coin",  "shib": "shiba-inu", "avax": "avalanche-2",
}


def fetch_prices(coins: list[str]) -> dict:
    ids = ",".join(coins)
    r = httpx.get(
        API,
        params={
            "ids": ids,
            "vs_currencies": "usd",
            "include_24hr_change": "true",
            "include_24hr_vol": "true",
            "include_market_cap": "true",
        },
        timeout=15,
    )
    r.raise_for_status()
    return r.json()


def format_price(p: float) -> str:
    if p >= 1000:  return f"${p:,.2f}"
    if p >= 1:     return f"${p:.4f}"
    return f"${p:.8f}".rstrip("0").rstrip(".")


def format_change(pct: float) -> Text:
    if pct is None:
        return Text("—", style="dim")
    arrow = "▲" if pct >= 0 else "▼"
    style = "green" if pct >= 0 else "red"
    return Text(f"{arrow} {pct:+.2f}%", style=style)


def format_big(n: float) -> str:
    if n is None:
        return "—"
    if n >= 1e12: return f"${n/1e12:.2f}T"
    if n >= 1e9:  return f"${n/1e9:.2f}B"
    if n >= 1e6:  return f"${n/1e6:.2f}M"
    if n >= 1e3:  return f"${n/1e3:.2f}K"
    return f"${n:.2f}"


def render_table(coins: list[str], data: dict) -> Table:
    table = Table(
        title=f"Crypto Ticker — {datetime.now().strftime('%H:%M:%S')}",
        title_style="bold",
        border_style="dim",
        show_lines=False,
    )
    table.add_column("Asset", style="bold")
    table.add_column("Price", justify="right")
    table.add_column("24h", justify="right")
    table.add_column("Volume", justify="right", style="dim")
    table.add_column("Market Cap", justify="right", style="dim")

    for coin in coins:
        entry = data.get(coin)
        if not entry:
            table.add_row(coin.upper(), "—", "—", "—", "—")
            continue
        price = entry.get("usd", 0)
        change = entry.get("usd_24h_change")
        vol = entry.get("usd_24h_vol")
        cap = entry.get("usd_market_cap")
        table.add_row(
            coin.upper(),
            format_price(price),
            format_change(change),
            format_big(vol),
            format_big(cap),
        )
    return table


def resolve(coins: list[str]) -> list[str]:
    return [ALIAS.get(c.lower(), c.lower()) for c in coins]


def main():
    parser = argparse.ArgumentParser(description="Live crypto prices in your terminal.")
    parser.add_argument("coins", nargs="*", help="Coin symbols (btc, eth, sol, ...)")
    parser.add_argument("-o", "--once", action="store_true", help="Print once and exit")
    parser.add_argument("-i", "--interval", type=int, default=15, help="Refresh interval (seconds)")
    args = parser.parse_args()

    coins = resolve(args.coins) if args.coins else DEFAULT_COINS

    try:
        if args.once:
            data = fetch_prices(coins)
            console.print(render_table(coins, data))
            return

        with Live(render_table(coins, {}), refresh_per_second=1, console=console) as live:
            while True:
                try:
                    data = fetch_prices(coins)
                    live.update(render_table(coins, data))
                except httpx.HTTPError:
                    pass
                time.sleep(args.interval)

    except KeyboardInterrupt:
        sys.exit(0)


if __name__ == "__main__":
    main()
