"""
Configuration for Bloomberg Terminal Clone
Uses yfinance (Yahoo Finance) + optional Finnhub as data backends.
"""
import os

# ── Data Source Configuration ────────────────────────────────────────────────
# yfinance (primary) -- no API key needed
# Finnhub (optional) -- free tier, 60 calls/min for sentiment features
# Set: export FINNHUB_API_KEY="your-key" for sentiment features
FINNHUB_API_KEY = os.environ.get("FINNHUB_API_KEY", "")
FINNHUB_BASE_URL = "https://finnhub.io/api/v1"

# Local watchlist file path
WATCHLIST_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "watchlist.json")

# ── Bloomberg Color Scheme (ANSI 256-color) ──────────────────────────────────
# Bloomberg uses amber/orange text on a dark navy/black background.

class Colors:
    """Bloomberg-authentic ANSI color codes."""
    RESET       = "\033[0m"
    BOLD        = "\033[1m"
    DIM         = "\033[2m"
    UNDERLINE   = "\033[4m"
    BLINK       = "\033[5m"
    REVERSE     = "\033[7m"

    # Bloomberg signature colors
    BG_BLACK    = "\033[48;5;0m"      # Pure black background
    BG_NAVY     = "\033[48;5;17m"     # Dark navy (Bloomberg panels)
    BG_DARK     = "\033[48;5;234m"    # Very dark gray
    BG_HEADER   = "\033[48;5;18m"     # Deep blue header bar
    BG_AMBER    = "\033[48;5;208m"    # Amber highlight bar
    BG_RED      = "\033[48;5;124m"    # Red alert bar
    BG_GREEN    = "\033[48;5;22m"     # Green bar
    BG_ORANGE   = "\033[48;5;166m"    # Orange highlight
    BG_DKBLUE   = "\033[48;5;19m"     # Dark blue panel

    # Text colors
    AMBER       = "\033[38;5;214m"    # Bloomberg amber/orange text
    ORANGE      = "\033[38;5;208m"    # Bright orange
    WHITE       = "\033[38;5;231m"    # Pure white
    YELLOW      = "\033[38;5;226m"    # Bright yellow
    GREEN       = "\033[38;5;46m"     # Bright green (positive)
    RED         = "\033[38;5;196m"    # Bright red (negative)
    CYAN        = "\033[38;5;51m"     # Cyan for highlights
    BLUE        = "\033[38;5;33m"     # Blue text
    LTBLUE      = "\033[38;5;117m"    # Light blue
    GRAY        = "\033[38;5;245m"    # Gray/muted text
    DKGRAY      = "\033[38;5;240m"    # Dark gray
    MAGENTA     = "\033[38;5;201m"    # Magenta for alerts
    LTGREEN     = "\033[38;5;119m"    # Light green
    LTYELLOW    = "\033[38;5;228m"    # Light yellow
    DKAMBER     = "\033[38;5;172m"    # Dark amber

    @staticmethod
    def up_down(value):
        """Return green for positive, red for negative, gray for zero."""
        try:
            v = float(value)
            if v > 0:
                return Colors.GREEN
            elif v < 0:
                return Colors.RED
            return Colors.GRAY
        except (ValueError, TypeError):
            return Colors.GRAY

    @staticmethod
    def up_down_arrow(value):
        """Return ▲ for positive, ▼ for negative."""
        try:
            v = float(value)
            if v > 0:
                return f"{Colors.GREEN}▲{Colors.RESET}"
            elif v < 0:
                return f"{Colors.RED}▼{Colors.RESET}"
            return " "
        except (ValueError, TypeError):
            return " "


# ── Box Drawing Characters ───────────────────────────────────────────────────
class Box:
    """Unicode box-drawing characters for Bloomberg-style panels."""
    # Double-line (Bloomberg signature)
    TL = "╔"
    TR = "╗"
    BL = "╚"
    BR = "╝"
    H  = "═"
    V  = "║"
    LT = "╠"
    RT = "╣"
    TT = "╦"
    BT = "╩"
    CR = "╬"

    # Single-line (for inner separators)
    tl = "┌"
    tr = "┐"
    bl = "└"
    br = "┘"
    h  = "─"
    v  = "│"
    lt = "├"
    rt = "┤"
    tt = "┬"
    bt = "┴"
    cr = "┼"

    # Mixed (double outer, single inner)
    DsL = "╟"  # double-V to single-H left
    DsR = "╢"  # double-V to single-H right


# ── Terminal dimensions ──────────────────────────────────────────────────────
DEFAULT_WIDTH = 120
DEFAULT_HEIGHT = 40

# ── Bloomberg function codes ─────────────────────────────────────────────────
FUNCTION_CODES = {
    "TOP":    "Market Overview / Top Stories",
    "QR":     "Quote - Real-time Security Quote",
    "GP":     "Price Graph (ASCII Chart)",
    "FA":     "Financial Analysis",
    "DES":    "Security Description / Profile",
    "COMP":   "Comparable Companies / Peers",
    "ANR":    "Analyst Recommendations",
    "ERN":    "Earnings Analysis",
    "MOV":    "Market Movers (Gainers/Losers)",
    "SENT":   "Market Sentiment",
    "BSNT":   "Bull/Bear Sentiment (Ticker)",
    "PORT":   "Portfolio / Watchlist",
    "HLDS":   "Holdings Analysis",
    "EST":    "Estimates & Forecasts",
    "LP":     "Launchpad - Multi-Panel Dashboard",
    "HELP":   "Help / Function Directory",
    "GRAB":   "Screen Capture",
    "EXIT":   "Exit Terminal",
}

# ── Launchpad (LP) configuration ──────────────────────────────────────────────
LP_DEFAULT_CHART_TICKER = "SPY"
LP_REFRESH_INTERVAL = 30  # seconds

LP_INDEX_TICKERS = ["SPY", "QQQ", "DIA", "IWM", "GLD", "BTC-USD"]

LP_SECTOR_TICKERS = [
    ("XLK", "Tech"), ("XLF", "Financl"), ("XLE", "Energy"),
    ("XLV", "Health"), ("XLY", "ConDisc"), ("XLP", "ConStpl"),
    ("XLI", "Indstrl"), ("XLU", "Utilits"), ("XLB", "Matrls"),
    ("XLRE", "RealEst"), ("XLC", "CommSvc"),
]
