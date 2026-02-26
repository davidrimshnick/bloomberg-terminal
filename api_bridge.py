"""
API Bridge - Data providers for the Bloomberg Terminal CLI.

Primary: yfinance (Yahoo Finance) - free, no API key needed.
Optional: Finnhub - free tier for sentiment/news/peers.
Local: WatchlistManager for JSON-based portfolio tracking.
"""
import json
import os
import time
import hashlib
import requests
from datetime import datetime, timedelta

import yfinance as yf
import pandas as pd

from config import FINNHUB_API_KEY, FINNHUB_BASE_URL, WATCHLIST_FILE

# ── Caching Infrastructure ──────────────────────────────────────────────────
CACHE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cache")

# Cache TTLs in seconds
CACHE_TTLS = {
    "quote": 60,
    "history": 3600,
    "financials": 86400,
    "profile": 86400,
    "earnings": 86400,
    "recommendations": 86400,
    "estimates": 86400,
    "holders": 86400,
    "peers": 86400,
    "movers": 300,
    "sentiment_market": 1800,
    "sentiment_ticker": 1800,
}


def _ensure_cache_dir():
    os.makedirs(CACHE_DIR, exist_ok=True)


def _cache_key(data_type, arguments):
    """Generate a deterministic cache key."""
    arg_str = json.dumps(arguments, sort_keys=True, default=str)
    return hashlib.md5(f"{data_type}:{arg_str}".encode()).hexdigest()


def _get_cached(data_type, arguments):
    """Check if we have a cached response."""
    _ensure_cache_dir()
    key = _cache_key(data_type, arguments)
    path = os.path.join(CACHE_DIR, f"{key}.json")
    if os.path.exists(path):
        try:
            age = time.time() - os.path.getmtime(path)
            max_age = CACHE_TTLS.get(data_type, 3600)
            if age < max_age:
                with open(path) as f:
                    return json.load(f)
        except (json.JSONDecodeError, OSError):
            pass
    return None


def _set_cached(data_type, arguments, data):
    """Cache a response."""
    _ensure_cache_dir()
    key = _cache_key(data_type, arguments)
    path = os.path.join(CACHE_DIR, f"{key}.json")
    try:
        with open(path, 'w') as f:
            json.dump(data, f, default=str)
    except (OSError, TypeError):
        pass


# ═══════════════════════════════════════════════════════════════════════════════
# YFinanceProvider - Primary data source (no API key needed)
# ═══════════════════════════════════════════════════════════════════════════════

class YFinanceProvider:
    """Primary data provider using yfinance (Yahoo Finance wrapper)."""

    def get_quote(self, symbol):
        """Get real-time quote data. Returns dict."""
        ticker = yf.Ticker(symbol)
        info = ticker.info
        if not info or info.get("regularMarketPrice") is None and info.get("currentPrice") is None:
            return None
        return {
            "symbol": symbol,
            "name": info.get("shortName", info.get("longName", symbol)),
            "price": info.get("currentPrice", info.get("regularMarketPrice")),
            "change": info.get("regularMarketChange"),
            "changePercent": info.get("regularMarketChangePercent"),
            "marketCap": info.get("marketCap"),
            "pe": info.get("trailingPE"),
            "forwardPE": info.get("forwardPE"),
            "eps": info.get("trailingEps"),
            "volume": info.get("volume", info.get("regularMarketVolume")),
            "avgVolume": info.get("averageVolume"),
            "dayLow": info.get("dayLow", info.get("regularMarketDayLow")),
            "dayHigh": info.get("dayHigh", info.get("regularMarketDayHigh")),
            "yearLow": info.get("fiftyTwoWeekLow"),
            "yearHigh": info.get("fiftyTwoWeekHigh"),
            "previousClose": info.get("previousClose", info.get("regularMarketPreviousClose")),
            "open": info.get("open", info.get("regularMarketOpen")),
            "dividendYield": info.get("dividendYield"),
            "beta": info.get("beta"),
            "exchange": info.get("exchange"),
        }

    def get_history(self, symbol, period="6mo", interval="1d"):
        """Get OHLCV history. Returns list of dicts."""
        ticker = yf.Ticker(symbol)
        df = ticker.history(period=period, interval=interval)
        if df is None or df.empty:
            return []
        records = []
        for date, row in df.iterrows():
            records.append({
                "date": date.strftime("%Y-%m-%d"),
                "open": round(float(row.get("Open", 0)), 2) if pd.notna(row.get("Open")) else None,
                "high": round(float(row.get("High", 0)), 2) if pd.notna(row.get("High")) else None,
                "low": round(float(row.get("Low", 0)), 2) if pd.notna(row.get("Low")) else None,
                "close": round(float(row.get("Close", 0)), 2) if pd.notna(row.get("Close")) else None,
                "volume": int(row.get("Volume", 0)) if pd.notna(row.get("Volume")) else 0,
            })
        return records

    def get_financials(self, symbol):
        """Get quarterly financial statements. Returns dict of dicts."""
        ticker = yf.Ticker(symbol)
        result = {
            "income_quarterly": self._df_to_dict(ticker.quarterly_income_stmt),
            "balance_quarterly": self._df_to_dict(ticker.quarterly_balance_sheet),
            "cashflow_quarterly": self._df_to_dict(ticker.quarterly_cashflow),
        }
        return result

    def get_company_profile(self, symbol):
        """Get company profile. Returns dict."""
        ticker = yf.Ticker(symbol)
        info = ticker.info
        if not info:
            return None

        ceo = "N/A"
        officers = info.get("companyOfficers", [])
        if officers:
            ceo = officers[0].get("name", "N/A")

        return {
            "name": info.get("longName", info.get("shortName", symbol)),
            "sector": info.get("sector", "N/A"),
            "industry": info.get("industry", "N/A"),
            "ceo": ceo,
            "employees": info.get("fullTimeEmployees"),
            "description": info.get("longBusinessSummary", "N/A"),
            "website": info.get("website", "N/A"),
            "exchange": info.get("exchange", "N/A"),
            "country": info.get("country", "N/A"),
            "city": info.get("city", "N/A"),
            "state": info.get("state", "N/A"),
            "phone": info.get("phone", "N/A"),
        }

    def get_earnings(self, symbol, limit=8):
        """Get earnings history. Returns list of dicts."""
        ticker = yf.Ticker(symbol)
        result = []

        # Try earnings_history first (has estimate vs actual)
        try:
            eh = ticker.earnings_history
            if eh is not None and not eh.empty:
                for idx, row in eh.iterrows():
                    # Index is typically a datetime (quarter end date)
                    if hasattr(idx, 'strftime'):
                        quarter_str = idx.strftime("Q%q %Y").replace("Q%q", f"Q{(idx.month-1)//3+1}")
                        quarter_str = f"Q{(idx.month-1)//3+1} {idx.year}"
                    else:
                        quarter_str = str(idx)
                    result.append({
                        "quarter": quarter_str,
                        "epsEstimate": self._safe_float(row.get("epsEstimate")),
                        "epsActual": self._safe_float(row.get("epsActual")),
                        "epsDifference": self._safe_float(row.get("epsDifference")),
                        "surprisePercent": self._safe_float(row.get("surprisePercent")),
                    })
                return result[:limit]
        except Exception:
            pass

        # Fallback to quarterly earnings
        try:
            qe = ticker.quarterly_earnings
            if qe is not None and not qe.empty:
                for idx, row in qe.iterrows():
                    result.append({
                        "quarter": str(idx),
                        "epsEstimate": self._safe_float(row.get("Estimate")),
                        "epsActual": self._safe_float(row.get("Actual")),
                        "epsDifference": self._safe_float(row.get("Surprise")),
                        "surprisePercent": None,
                        "revenue": self._safe_float(row.get("Revenue")),
                    })
                return result[:limit]
        except Exception:
            pass

        return result

    def get_recommendations(self, symbol):
        """Get analyst recommendations. Returns dict with 'recommendations' and 'summary'."""
        ticker = yf.Ticker(symbol)
        recs = []

        # Try upgrades_downgrades first (individual analyst actions)
        try:
            ud = getattr(ticker, 'upgrades_downgrades', None)
            if ud is not None and not ud.empty:
                for idx, row in ud.head(20).iterrows():
                    date_str = str(idx)[:10] if hasattr(idx, 'strftime') else str(idx)[:10]
                    recs.append({
                        "date": date_str,
                        "firm": str(row.get("Firm", "N/A")),
                        "toGrade": str(row.get("ToGrade", "N/A")),
                        "fromGrade": str(row.get("FromGrade", "")),
                        "action": str(row.get("Action", "N/A")),
                    })
        except Exception:
            pass

        info = ticker.info
        summary = {
            "targetMeanPrice": info.get("targetMeanPrice"),
            "targetHighPrice": info.get("targetHighPrice"),
            "targetLowPrice": info.get("targetLowPrice"),
            "targetMedianPrice": info.get("targetMedianPrice"),
            "numberOfAnalysts": info.get("numberOfAnalystOpinions"),
            "recommendationKey": info.get("recommendationKey", "N/A"),
            "recommendationMean": info.get("recommendationMean"),
        }

        return {"recommendations": recs, "summary": summary}

    def get_earnings_estimates(self, symbol):
        """Get forward estimates for EST screen. Returns dict."""
        ticker = yf.Ticker(symbol)
        info = ticker.info
        result = {
            "forwardEps": info.get("forwardEps"),
            "trailingEps": info.get("trailingEps"),
            "forwardPE": info.get("forwardPE"),
            "trailingPE": info.get("trailingPE"),
            "earningsGrowth": info.get("earningsGrowth"),
            "revenueGrowth": info.get("revenueGrowth"),
            "pegRatio": info.get("pegRatio"),
            "targetMeanPrice": info.get("targetMeanPrice"),
            "targetHighPrice": info.get("targetHighPrice"),
            "targetLowPrice": info.get("targetLowPrice"),
            "numberOfAnalysts": info.get("numberOfAnalystOpinions"),
            "recommendationKey": info.get("recommendationKey"),
        }

        # Try to get analyst price targets
        try:
            apt = getattr(ticker, 'analyst_price_targets', None)
            if apt is not None and hasattr(apt, '__len__') and len(apt) > 0:
                result["priceTargets"] = apt
        except Exception:
            pass

        return result

    def get_holders(self, symbol):
        """Get holders data. Returns dict with institutional/major/mutualFund sections."""
        ticker = yf.Ticker(symbol)
        result = {}

        try:
            ih = ticker.institutional_holders
            if ih is not None and not ih.empty:
                result["institutional"] = []
                for _, row in ih.iterrows():
                    result["institutional"].append({
                        "holder": str(row.get("Holder", "N/A")),
                        "shares": self._safe_int(row.get("Shares")),
                        "value": self._safe_float(row.get("Value")),
                        "pctOut": self._safe_float(row.get("% Out", row.get("pctHeld"))),
                        "dateReported": str(row.get("Date Reported", "N/A")),
                    })
        except Exception:
            pass

        try:
            mh = ticker.major_holders
            if mh is not None and not mh.empty:
                result["major"] = []
                for idx, row in mh.iterrows():
                    result["major"].append({
                        "label": str(row.iloc[1]) if len(row) > 1 else str(idx),
                        "value": str(row.iloc[0]) if len(row) > 0 else "N/A",
                    })
        except Exception:
            pass

        try:
            mfh = ticker.mutualfund_holders
            if mfh is not None and not mfh.empty:
                result["mutualFunds"] = []
                for _, row in mfh.iterrows():
                    result["mutualFunds"].append({
                        "holder": str(row.get("Holder", "N/A")),
                        "shares": self._safe_int(row.get("Shares")),
                        "value": self._safe_float(row.get("Value")),
                        "pctOut": self._safe_float(row.get("% Out", row.get("pctHeld"))),
                        "dateReported": str(row.get("Date Reported", "N/A")),
                    })
        except Exception:
            pass

        return result

    def get_peers(self, symbol):
        """Get sector/industry info for peer matching. Returns tuple (sector, industry)."""
        ticker = yf.Ticker(symbol)
        info = ticker.info
        return info.get("sector", ""), info.get("industry", "")

    def get_market_movers(self):
        """Get market gainers, losers, and most active.
        Falls back to querying major tickers if screener unavailable."""
        # Fallback: batch-download major tickers and sort by daily change
        major_tickers = [
            "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "TSLA", "META",
            "BRK-B", "JPM", "V", "UNH", "MA", "HD", "PG", "JNJ",
            "XOM", "BAC", "DIS", "NFLX", "INTC", "AMD", "CRM",
            "ORCL", "ADBE", "CSCO", "PEP", "KO", "ABT", "MRK", "TMO",
            "WMT", "CVX", "LLY", "AVGO", "COST", "ABBV", "ACN",
        ]
        try:
            data = yf.download(major_tickers, period="2d", group_by="ticker", progress=False, threads=True)
            results = []
            for ticker in major_tickers:
                try:
                    if ticker in data.columns.get_level_values(0):
                        ticker_data = data[ticker]
                        closes = ticker_data["Close"].dropna()
                        volumes = ticker_data["Volume"].dropna()
                        if len(closes) >= 2:
                            prev = float(closes.iloc[-2])
                            curr = float(closes.iloc[-1])
                            change = curr - prev
                            change_pct = (change / prev * 100) if prev != 0 else 0
                            vol = int(volumes.iloc[-1]) if len(volumes) > 0 else 0
                            results.append({
                                "symbol": ticker,
                                "name": ticker,  # Name will be enriched in screen
                                "price": round(curr, 2),
                                "change": round(change, 2),
                                "changePercent": round(change_pct, 2),
                                "volume": vol,
                            })
                except Exception:
                    continue

            return {
                "gainers": sorted(results, key=lambda x: x.get("changePercent", 0), reverse=True)[:10],
                "losers": sorted(results, key=lambda x: x.get("changePercent", 0))[:10],
                "active": sorted(results, key=lambda x: x.get("volume", 0), reverse=True)[:10],
            }
        except Exception:
            return {"gainers": [], "losers": [], "active": []}

    @staticmethod
    def _df_to_dict(df):
        """Convert a pandas DataFrame to a serializable dict.
        Returns {period_date: {metric: value, ...}, ...}"""
        if df is None or df.empty:
            return {}
        result = {}
        for col in df.columns:
            col_key = col.strftime("%Y-%m-%d") if hasattr(col, 'strftime') else str(col)
            result[col_key] = {}
            for idx in df.index:
                val = df.loc[idx, col]
                if pd.isna(val):
                    result[col_key][str(idx)] = None
                else:
                    result[col_key][str(idx)] = float(val) if isinstance(val, (int, float)) else val
        return result

    @staticmethod
    def _safe_float(val):
        """Safely convert to float."""
        if val is None or (isinstance(val, float) and pd.isna(val)):
            return None
        try:
            return float(val)
        except (ValueError, TypeError):
            return None

    @staticmethod
    def _safe_int(val):
        """Safely convert to int."""
        if val is None or (isinstance(val, float) and pd.isna(val)):
            return None
        try:
            return int(float(val))
        except (ValueError, TypeError):
            return None


# ═══════════════════════════════════════════════════════════════════════════════
# FinnhubProvider - Optional sentiment/news/peers (requires free API key)
# ═══════════════════════════════════════════════════════════════════════════════

class FinnhubProvider:
    """Optional data provider for sentiment, news, and peers."""

    def __init__(self, api_key=""):
        self.api_key = api_key
        self.base_url = FINNHUB_BASE_URL

    @property
    def available(self):
        return bool(self.api_key)

    def _get(self, endpoint, params=None):
        """Make authenticated GET request to Finnhub."""
        if not self.api_key:
            return None
        params = params or {}
        params["token"] = self.api_key
        try:
            resp = requests.get(f"{self.base_url}{endpoint}", params=params, timeout=10)
            if resp.status_code == 200:
                return resp.json()
        except (requests.exceptions.RequestException, ValueError):
            pass
        return None

    def get_market_sentiment(self):
        """Get general market news. Returns list of news items."""
        news = self._get("/news", {"category": "general"})
        if not news:
            return None
        items = []
        for item in news[:15]:
            items.append({
                "headline": item.get("headline", ""),
                "source": item.get("source", ""),
                "datetime": datetime.fromtimestamp(item.get("datetime", 0)).strftime("%Y-%m-%d %H:%M")
                           if item.get("datetime") else "",
                "summary": item.get("summary", ""),
                "url": item.get("url", ""),
                "category": item.get("category", ""),
            })
        return items

    def get_ticker_sentiment(self, symbol):
        """Get ticker-specific sentiment data. Returns dict."""
        rec = self._get("/stock/recommendation", {"symbol": symbol})
        now = datetime.now()
        week_ago = now - timedelta(days=7)
        news = self._get("/company-news", {
            "symbol": symbol,
            "from": week_ago.strftime("%Y-%m-%d"),
            "to": now.strftime("%Y-%m-%d"),
        })

        result = {"recommendations": [], "news": []}

        if rec:
            for r in rec[:6]:
                result["recommendations"].append({
                    "period": r.get("period", ""),
                    "strongBuy": r.get("strongBuy", 0),
                    "buy": r.get("buy", 0),
                    "hold": r.get("hold", 0),
                    "sell": r.get("sell", 0),
                    "strongSell": r.get("strongSell", 0),
                })

        if news:
            for item in news[:10]:
                result["news"].append({
                    "headline": item.get("headline", ""),
                    "source": item.get("source", ""),
                    "datetime": datetime.fromtimestamp(item.get("datetime", 0)).strftime("%Y-%m-%d %H:%M")
                               if item.get("datetime") else "",
                })

        return result

    def get_peers(self, symbol):
        """Get peer companies. Returns list of ticker symbols."""
        peers = self._get("/stock/peers", {"symbol": symbol})
        if peers and isinstance(peers, list):
            # Remove the symbol itself from peers
            return [p for p in peers if p != symbol]
        return None


# ═══════════════════════════════════════════════════════════════════════════════
# WatchlistManager - Local JSON file for portfolio tracking
# ═══════════════════════════════════════════════════════════════════════════════

class WatchlistManager:
    """Manages local JSON watchlist file."""

    def __init__(self, filepath):
        self.filepath = filepath

    def load(self):
        """Load watchlist from JSON file. Returns list of symbol strings."""
        if not os.path.exists(self.filepath):
            return []
        try:
            with open(self.filepath, 'r') as f:
                data = json.load(f)
                return data.get("symbols", [])
        except (json.JSONDecodeError, OSError):
            return []

    def save(self, symbols):
        """Save watchlist to JSON file."""
        with open(self.filepath, 'w') as f:
            json.dump({
                "symbols": symbols,
                "updated": datetime.now().isoformat()
            }, f, indent=2)

    def add(self, symbol):
        """Add a symbol to the watchlist. Returns updated list."""
        symbols = self.load()
        symbol = symbol.upper().strip()
        if symbol not in symbols:
            symbols.append(symbol)
            self.save(symbols)
        return symbols

    def remove(self, symbol):
        """Remove a symbol from the watchlist. Returns updated list."""
        symbols = self.load()
        symbol = symbol.upper().strip()
        if symbol in symbols:
            symbols.remove(symbol)
            self.save(symbols)
        return symbols

    def get_with_quotes(self, yf_provider):
        """Load watchlist and fetch live quotes for each symbol."""
        symbols = self.load()
        if not symbols:
            return []
        results = []
        for sym in symbols:
            try:
                quote = yf_provider.get_quote(sym)
                if quote:
                    results.append(quote)
                else:
                    results.append({"symbol": sym, "error": True})
            except Exception:
                results.append({"symbol": sym, "error": True})
        return results


# ── Module-level provider instances ─────────────────────────────────────────
yf_provider = YFinanceProvider()
finnhub_provider = FinnhubProvider(FINNHUB_API_KEY)
watchlist_mgr = WatchlistManager(WATCHLIST_FILE)
