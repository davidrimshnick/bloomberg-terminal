"""
Finance API Client - High-level data service with caching.
Wraps yfinance + Finnhub providers from api_bridge.
"""
from api_bridge import (
    yf_provider, finnhub_provider, watchlist_mgr,
    _get_cached, _set_cached
)


# ── Number Formatting Utilities ─────────────────────────────────────────────

def _clean_number(s):
    """Clean a string into a number, handling $, %, commas, B/M/K/T suffixes."""
    if s is None:
        return None
    if isinstance(s, (int, float)):
        return float(s)
    if not s or s in ('N/A', '-', '', 'None', 'null'):
        return None
    s = str(s).strip().replace(',', '').replace('$', '').replace('%', '')
    multiplier = 1
    if s.endswith('T'):
        s = s[:-1]
        multiplier = 1e12
    elif s.endswith('B'):
        s = s[:-1]
        multiplier = 1e9
    elif s.endswith('M'):
        s = s[:-1]
        multiplier = 1e6
    elif s.endswith('K'):
        s = s[:-1]
        multiplier = 1e3
    try:
        return float(s) * multiplier
    except ValueError:
        return None


def _fmt_number(val, decimals=2, prefix="", suffix=""):
    """Format a number with commas and optional prefix/suffix."""
    if val is None:
        return "N/A"
    try:
        v = float(val)
        if abs(v) >= 1e12:
            return f"{prefix}{v/1e12:,.{decimals}f}T{suffix}"
        elif abs(v) >= 1e9:
            return f"{prefix}{v/1e9:,.{decimals}f}B{suffix}"
        elif abs(v) >= 1e6:
            return f"{prefix}{v/1e6:,.{decimals}f}M{suffix}"
        elif abs(v) >= 1e3:
            return f"{prefix}{v:,.{decimals}f}{suffix}"
        else:
            return f"{prefix}{v:,.{decimals}f}{suffix}"
    except (ValueError, TypeError):
        return str(val)


def _fmt_price(val):
    """Format as price."""
    return _fmt_number(val, decimals=2, prefix="")


def _fmt_pct(val):
    """Format as percentage."""
    if val is None:
        return "N/A"
    try:
        return f"{float(val):+.2f}%"
    except (ValueError, TypeError):
        return str(val)


def _fmt_large(val):
    """Format large numbers (market cap, volume, etc.)."""
    return _fmt_number(val, decimals=2)


# ═══════════════════════════════════════════════════════════════════════════════
# DataService - High-level API with caching
# ═══════════════════════════════════════════════════════════════════════════════

class DataService:
    """High-level data service with caching. Returns structured Python dicts."""

    def get_quote(self, symbol):
        """Get real-time quote. Returns dict or None."""
        cached = _get_cached("quote", {"symbol": symbol})
        if cached:
            return cached
        data = yf_provider.get_quote(symbol)
        if data:
            _set_cached("quote", {"symbol": symbol}, data)
        return data

    def get_history(self, symbol, period="6mo"):
        """Get price history. Returns list of dicts."""
        cached = _get_cached("history", {"symbol": symbol, "period": period})
        if cached:
            return cached
        data = yf_provider.get_history(symbol, period=period)
        if data:
            _set_cached("history", {"symbol": symbol, "period": period}, data)
        return data

    def get_financials(self, symbol):
        """Get quarterly financial statements. Returns dict."""
        cached = _get_cached("financials", {"symbol": symbol})
        if cached:
            return cached
        data = yf_provider.get_financials(symbol)
        if data:
            _set_cached("financials", {"symbol": symbol}, data)
        return data

    def get_company_profile(self, symbol):
        """Get company profile. Returns dict or None."""
        cached = _get_cached("profile", {"symbol": symbol})
        if cached:
            return cached
        data = yf_provider.get_company_profile(symbol)
        if data:
            _set_cached("profile", {"symbol": symbol}, data)
        return data

    def get_earnings(self, symbol, limit=8):
        """Get earnings history. Returns list of dicts."""
        cached = _get_cached("earnings", {"symbol": symbol})
        if cached:
            return cached[:limit]
        data = yf_provider.get_earnings(symbol, limit=limit)
        if data:
            _set_cached("earnings", {"symbol": symbol}, data)
        return data

    def get_recommendations(self, symbol):
        """Get analyst recommendations. Returns dict with 'recommendations' and 'summary'."""
        cached = _get_cached("recommendations", {"symbol": symbol})
        if cached:
            return cached
        data = yf_provider.get_recommendations(symbol)
        if data:
            _set_cached("recommendations", {"symbol": symbol}, data)
        return data

    def get_earnings_estimates(self, symbol):
        """Get forward estimates. Returns dict."""
        cached = _get_cached("estimates", {"symbol": symbol})
        if cached:
            return cached
        data = yf_provider.get_earnings_estimates(symbol)
        if data:
            _set_cached("estimates", {"symbol": symbol}, data)
        return data

    def get_holders(self, symbol):
        """Get holders data. Returns dict."""
        cached = _get_cached("holders", {"symbol": symbol})
        if cached:
            return cached
        data = yf_provider.get_holders(symbol)
        if data:
            _set_cached("holders", {"symbol": symbol}, data)
        return data

    def get_peers(self, symbol):
        """Get peer companies. Tries Finnhub first, falls back to yfinance sector.
        Returns list of ticker symbols, or dict with sector/industry."""
        cached = _get_cached("peers", {"symbol": symbol})
        if cached:
            return cached
        # Try Finnhub first (better peer data)
        peers = finnhub_provider.get_peers(symbol)
        if peers:
            _set_cached("peers", {"symbol": symbol}, peers)
            return peers
        # Fallback to yfinance sector info
        sector, industry = yf_provider.get_peers(symbol)
        result = {"sector": sector, "industry": industry, "symbols": []}
        _set_cached("peers", {"symbol": symbol}, result)
        return result

    def get_market_movers(self):
        """Get market gainers, losers, most active. Returns dict."""
        cached = _get_cached("movers", {})
        if cached:
            return cached
        data = yf_provider.get_market_movers()
        if data:
            _set_cached("movers", {}, data)
        return data

    def get_market_sentiment(self):
        """Get market sentiment (Finnhub). Returns list or None."""
        if not finnhub_provider.available:
            return None
        cached = _get_cached("sentiment_market", {})
        if cached:
            return cached
        data = finnhub_provider.get_market_sentiment()
        if data:
            _set_cached("sentiment_market", {}, data)
        return data

    def get_ticker_sentiment(self, symbol):
        """Get ticker sentiment (Finnhub). Returns dict or None."""
        if not finnhub_provider.available:
            return None
        cached = _get_cached("sentiment_ticker", {"symbol": symbol})
        if cached:
            return cached
        data = finnhub_provider.get_ticker_sentiment(symbol)
        if data:
            _set_cached("sentiment_ticker", {"symbol": symbol}, data)
        return data

    # ── Watchlist Methods ────────────────────────────────────────────────────

    def get_watchlist(self):
        """Get watchlist symbols. Returns list of strings."""
        return watchlist_mgr.load()

    def add_to_watchlist(self, symbol):
        """Add symbol to watchlist. Returns updated list."""
        return watchlist_mgr.add(symbol)

    def remove_from_watchlist(self, symbol):
        """Remove symbol from watchlist. Returns updated list."""
        return watchlist_mgr.remove(symbol)

    def get_watchlist_with_quotes(self):
        """Get watchlist with live quotes. Returns list of dicts."""
        return watchlist_mgr.get_with_quotes(yf_provider)


# ── Module-level convenience ────────────────────────────────────────────────
api = DataService()
clean_num = _clean_number
fmt_num = _fmt_number
fmt_price = _fmt_price
fmt_pct = _fmt_pct
fmt_large = _fmt_large
