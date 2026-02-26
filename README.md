# Bloomberg Terminal Clone

A Bloomberg Terminal clone for the command line, powered by **yfinance** (free, no API key required) with optional **Finnhub** integration for news and sentiment.

```
╔══════════════════════════════════════════════════════════════════════╗
║                                                                    ║
║   ██████╗ ██╗      ██████╗  ██████╗ ███╗   ███╗██████╗ ██████╗    ║
║   ██╔══██╗██║     ██╔═══██╗██╔═══██╗████╗ ████║██╔══██╗██╔══██╗   ║
║   ██████╔╝██║     ██║   ██║██║   ██║██╔████╔██║██████╔╝██████╔╝   ║
║   ██╔══██╗██║     ██║   ██║██║   ██║██║╚██╔╝██║██╔══██╗██╔══██╗   ║
║   ██████╔╝███████╗╚██████╔╝╚██████╔╝██║ ╚═╝ ██║██████╔╝██║  ██║  ║
║   ╚═════╝ ╚══════╝ ╚═════╝  ╚═════╝ ╚═╝     ╚═╝╚═════╝ ╚═╝  ╚═╝ ║
║                                                                    ║
║              OPEN SOURCE FINANCIAL DATA                            ║
╚══════════════════════════════════════════════════════════════════════╝
```

## Setup

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. (Optional) Set Finnhub API key for news & sentiment features
#    Get a free key at https://finnhub.io
export FINNHUB_API_KEY="your-key-here"

# 3. Launch
python3 terminal.py
```

> **No API key is required** for quotes, charts, financials, earnings, analyst ratings, holdings, or market movers. All of these use yfinance which is completely free. The Finnhub key only adds market news and sentiment analysis.

## Bloomberg Function Codes

| Code   | Function                      | Requires Ticker? | Data Source |
|--------|-------------------------------|:-----------------:|-------------|
| `TOP`  | Market Overview Dashboard     | No                | yfinance    |
| `QR`   | Real-time Security Quote      | Yes               | yfinance    |
| `GP`   | Price Graph (ASCII Chart)     | Yes               | yfinance    |
| `FA`   | Financial Analysis            | Yes               | yfinance    |
| `DES`  | Security Description/Profile  | Yes               | yfinance    |
| `COMP` | Comparable Companies/Peers    | Yes               | Finnhub + yfinance |
| `ERN`  | Earnings Analysis             | Yes               | yfinance    |
| `EST`  | Earnings Estimates & Targets  | Yes               | yfinance    |
| `ANR`  | Analyst Recommendations       | Yes               | yfinance    |
| `MOV`  | Market Movers (Gainers/Losers)| No                | yfinance    |
| `SENT` | Market Sentiment & News       | No                | Finnhub     |
| `BSNT` | Bull/Bear Ticker Sentiment    | Yes               | Finnhub + yfinance |
| `PORT` | Portfolio / Watchlist          | No                | Local JSON  |
| `HLDS` | Holdings Analysis             | Yes               | yfinance    |
| `LP`   | Launchpad (multi-panel live)   | No                | All sources |
| `HELP` | Function Directory            | No                | —           |
| `EXIT` | Exit Terminal                 | No                | —           |

## Usage Examples

```bash
# Interactive mode
python3 terminal.py

# At the Bloomberg prompt:
LP                 # Launchpad — live multi-panel dashboard
AAPL QR            # Apple quote
TSLA GP 1Y         # Tesla 1-year chart
NVDA FA            # NVIDIA financials
MSFT DES           # Microsoft description
AMZN ERN           # Amazon earnings
GOOGL COMP         # Google peers
AAPL ANR           # Apple analyst recommendations
AAPL EST           # Apple earnings estimates
TOP                # Market overview
MOV                # Market movers (gainers/losers/active)
SENT               # Market sentiment & news
AAPL BSNT          # Apple bull/bear analysis
AAPL HLDS          # Apple institutional holders
PORT               # Your watchlist
PORT ADD AAPL      # Add to watchlist
PORT DEL AAPL      # Remove from watchlist

# Non-interactive / one-shot mode
python3 terminal.py AAPL QR
python3 terminal.py TOP
python3 terminal.py TSLA GP 1Y
```

## Graph Periods

For the `GP` (Price Graph) function, append a period:

| Period | Description  |
|--------|--------------|
| `1W`   | 1 Week       |
| `1M`   | 1 Month      |
| `3M`   | 3 Months     |
| `6M`   | 6 Months (default) |
| `1Y`   | 1 Year       |
| `2Y`   | 2 Years      |
| `5Y`   | 5 Years      |

## Features

- **Authentic Bloomberg UI** — Amber/orange on black, double-line box drawing, status bars
- **Live Launchpad Dashboard** — 7-panel tiled view with indices, sectors, movers, chart, watchlist, news — auto-refreshes every 30s
- **Free Real-time Data** — No API keys needed for core features (yfinance)
- **15 Function Screens** — Quotes, charts, financials, earnings, analyst ratings, estimates, sentiment, holdings, and more
- **ASCII Charts** — Area charts with trend coloring (green up, red down)
- **Market Movers** — Top gainers, losers, and most active stocks
- **Portfolio Watchlist** — Local watchlist with add/remove and live quotes
- **Tab Completion** — Auto-complete ticker symbols and function codes
- **Command Memory** — Bloomberg-style "last security" context
- **Response Caching** — Quotes cached 60s, fundamentals 24hr, movers 5min
- **One-shot Mode** — Use from shell scripts: `python3 terminal.py AAPL QR`
- **Graceful Degradation** — Finnhub features show helpful setup message when no key is set

## Architecture

```
terminal.py        Main REPL loop, command parser, splash screen
├── config.py      Colors, box-drawing chars, function codes, settings
├── ui.py          Rendering engine (tables, charts, panels, bars)
├── screens.py     Bloomberg screen implementations (TOP, QR, GP, etc.)
├── finance_api.py Data service wrapper with formatting helpers
└── api_bridge.py  Data providers (yfinance, Finnhub, watchlist manager)
```

## Requirements

- Python 3.8+
- Terminal with UTF-8 and 256-color support
- `yfinance` and `requests` (installed via `pip install -r requirements.txt`)
- Optional: Finnhub API key (free at [finnhub.io](https://finnhub.io)) for news/sentiment

## Debug Mode

```bash
export BB_DEBUG=1
python3 terminal.py
```

Shows full stack traces on errors.
