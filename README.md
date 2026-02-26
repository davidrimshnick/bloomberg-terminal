# Bloomberg Terminal Clone

A pixel-perfect Bloomberg Terminal clone for the Linux CLI, powered by the **Perplexity Finance API**.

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
║              PERPLEXITY PROFESSIONAL SERVICE                       ║
╚══════════════════════════════════════════════════════════════════════╝
```

## Setup

```bash
# 1. Set your Perplexity API key
export PPLX_API_KEY="pplx-your-api-key-here"

# 2. Install dependencies
pip install -r requirements.txt

# 3. Launch
python3 terminal.py
```

## Bloomberg Function Codes

| Code   | Function                      | Requires Ticker? |
|--------|-------------------------------|:-----------------:|
| `TOP`  | Market Overview Dashboard     | No               |
| `QR`   | Real-time Security Quote      | Yes              |
| `GP`   | Price Graph (ASCII Chart)     | Yes              |
| `FA`   | Financial Analysis            | Yes              |
| `DES`  | Security Description/Profile  | Yes              |
| `COMP` | Comparable Companies/Peers    | Yes              |
| `ERN`  | Earnings Analysis             | Yes              |
| `MOV`  | Market Movers                 | No               |
| `SENT` | Market Sentiment              | No               |
| `BSNT` | Bull/Bear Ticker Sentiment    | Yes              |
| `PORT` | Portfolio / Watchlist         | No               |
| `HLDS` | Holdings Analysis             | Yes              |
| `HELP` | Function Directory            | No               |
| `EXIT` | Exit Terminal                 | No               |

## Usage Examples

```bash
# Interactive mode
python3 terminal.py

# At the Bloomberg prompt:
AAPL QR            # Apple quote
TSLA GP 1Y         # Tesla 1-year chart
NVDA FA            # NVIDIA financials
MSFT DES           # Microsoft description
AMZN ERN           # Amazon earnings
GOOGL COMP         # Google peers
TOP                # Market overview
SENT               # Market sentiment
AAPL BSNT          # Apple bull/bear analysis
SPY HLDS           # S&P 500 ETF holdings
PORT               # Your watchlist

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
- **Real-time Data** — Powered by Perplexity Finance API (Sonar model)
- **13+ Function Screens** — Quotes, charts, financials, earnings, sentiment, holdings
- **ASCII Charts** — Area charts with trend coloring (green up, red down)
- **Tab Completion** — Auto-complete ticker symbols and function codes
- **Command Memory** — Bloomberg-style "last security" context
- **Response Caching** — 5-min cache for quotes, 1-hour for fundamentals
- **One-shot Mode** — Use from shell scripts: `python3 terminal.py AAPL QR`

## Architecture

```
terminal.py      Main REPL loop, command parser, splash screen
├── config.py    Colors, box-drawing chars, function codes
├── ui.py        Rendering engine (tables, charts, panels, bars)
├── screens.py   Bloomberg screen implementations (TOP, QR, GP, etc.)
├── finance_api.py  API client wrapper with formatting helpers
└── api_bridge.py   HTTP bridge to Perplexity Sonar API
```

## Requirements

- Python 3.8+
- Terminal with UTF-8 and 256-color support
- Perplexity API key (get one at https://www.perplexity.ai/settings/api)
- `requests` library

## Debug Mode

```bash
export BB_DEBUG=1
python3 terminal.py
```
