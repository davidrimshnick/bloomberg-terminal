"""
Bloomberg Terminal Functions
Each function implements a Bloomberg-style screen/page.
"""
import os
import re
import sys
from datetime import datetime, timedelta
from config import Colors as C, Box as B, FUNCTION_CODES
from ui import (
    get_term_size, render_table, render_ascii_chart, sparkline,
    draw_header_bar, draw_status_line, draw_single_sep, draw_box,
    pad, truncate, show_loading, clear_loading, render_page,
    visible_len, merge_panels_horizontal
)
from finance_api import api, clean_num, fmt_num, fmt_price, fmt_pct, fmt_large


def _safe_get(data, *keys, default="N/A"):
    """Safely extract nested dict values."""
    current = data
    for k in keys:
        if isinstance(current, dict):
            current = current.get(k, default)
        else:
            return default
    return current if current not in (None, '') else default


def _fmt_val(val, default="N/A"):
    """Format a value for display, returning default if None."""
    if val is None:
        return default
    return str(val)


# ═══════════════════════════════════════════════════════════════════════════════
# TOP - Market Overview
# ═══════════════════════════════════════════════════════════════════════════════

def screen_top(width):
    """TOP - Market overview / dashboard."""
    lines = []
    w = width

    # Title bar
    lines.append(draw_header_bar(" MARKET OVERVIEW", w, bg=C.BG_AMBER, fg="\033[38;5;0m"))
    lines.append("")

    # ── Market Sentiment ──
    show_loading("Fetching market data", w)
    sentiment_data = api.get_market_sentiment()
    clear_loading(w)

    if sentiment_data:
        lines.append(f"  {C.AMBER}{C.BOLD}MARKET NEWS{C.RESET}")
        lines.append(f"  {C.AMBER}{'─' * (w - 4)}{C.RESET}")
        for item in sentiment_data[:5]:
            headline = item.get("headline", "")[:w-20]
            source = item.get("source", "")
            dt = item.get("datetime", "")
            lines.append(f"  {C.WHITE}{headline}{C.RESET}")
            lines.append(f"    {C.DKGRAY}{source}  {dt}{C.RESET}")
        lines.append("")
    else:
        lines.append(f"  {C.GRAY}Set FINNHUB_API_KEY for market news headlines{C.RESET}")
        lines.append("")

    # ── Market Movers ──
    show_loading("Fetching market movers", w)
    movers = api.get_market_movers()
    clear_loading(w)

    if not movers:
        lines.append(f"  {C.RED}Could not fetch market data. Check your connection.{C.RESET}")
        return render_page(lines, security="", page_name="TOP", width=w)

    # Gainers table
    gainers = movers.get("gainers", [])
    if gainers:
        lines.append(f"  {C.GREEN}{C.BOLD}▲ TOP GAINERS{C.RESET}")
        lines.append(f"  {C.DKGRAY}{'─' * (w - 4)}{C.RESET}")
        headers = ["Symbol", "Price", "Change", "Chg%"]
        rows = []
        for g in gainers[:5]:
            rows.append([
                g.get("symbol", "N/A"),
                fmt_price(g.get("price")),
                fmt_price(g.get("change")),
                fmt_pct(g.get("changePercent")),
            ])
        tbl = render_table(headers, rows,
                          col_widths=[10, 12, 12, 12],
                          align=['left', 'right', 'right', 'right'],
                          highlight_cols={2: lambda v: C.GREEN, 3: lambda v: C.GREEN})
        lines.extend(tbl)
    lines.append("")

    # Losers table
    losers = movers.get("losers", [])
    if losers:
        lines.append(f"  {C.RED}{C.BOLD}▼ TOP LOSERS{C.RESET}")
        lines.append(f"  {C.DKGRAY}{'─' * (w - 4)}{C.RESET}")
        headers = ["Symbol", "Price", "Change", "Chg%"]
        rows = []
        for g in losers[:5]:
            rows.append([
                g.get("symbol", "N/A"),
                fmt_price(g.get("price")),
                fmt_price(g.get("change")),
                fmt_pct(g.get("changePercent")),
            ])
        tbl = render_table(headers, rows,
                          col_widths=[10, 12, 12, 12],
                          align=['left', 'right', 'right', 'right'],
                          highlight_cols={2: lambda v: C.RED, 3: lambda v: C.RED})
        lines.extend(tbl)
    lines.append("")

    # Most Active
    active = movers.get("active", [])
    if active:
        lines.append(f"  {C.CYAN}{C.BOLD}◆ MOST ACTIVE{C.RESET}")
        lines.append(f"  {C.DKGRAY}{'─' * (w - 4)}{C.RESET}")
        headers = ["Symbol", "Price", "Change", "Chg%", "Volume"]
        rows = []
        for g in active[:5]:
            rows.append([
                g.get("symbol", "N/A"),
                fmt_price(g.get("price")),
                fmt_price(g.get("change")),
                fmt_pct(g.get("changePercent")),
                fmt_large(g.get("volume")),
            ])
        tbl = render_table(headers, rows,
                          col_widths=[10, 12, 12, 12, 14],
                          align=['left', 'right', 'right', 'right', 'right'],
                          highlight_cols={2: lambda v: C.up_down(clean_num(v))})
        lines.extend(tbl)

    return render_page(lines, security="", page_name="TOP", width=w)


# ═══════════════════════════════════════════════════════════════════════════════
# QR - Quote
# ═══════════════════════════════════════════════════════════════════════════════

def screen_quote(symbol, width):
    """QR - Real-time security quote."""
    lines = []
    w = width

    lines.append(draw_header_bar(f" {symbol} Equity  QR  Quote", w, bg=C.BG_AMBER, fg="\033[38;5;0m"))

    show_loading(f"Fetching quote for {symbol}", w)
    try:
        data = api.get_quote(symbol)
    except Exception as e:
        data = None
    clear_loading(w)

    if not data:
        lines.append("")
        lines.append(f"  {C.RED}No data found for {symbol}. Verify the ticker symbol.{C.RESET}")
        return render_page(lines, security=f"{symbol} Equity", page_name="QR", width=w)

    price = data.get("price")
    change = data.get("change")
    chg_pct = data.get("changePercent")
    name = data.get("name", symbol)

    chg_num = clean_num(change)
    chg_color = C.GREEN if chg_num and chg_num > 0 else C.RED if chg_num and chg_num < 0 else C.WHITE
    arrow = "▲" if chg_num and chg_num > 0 else "▼" if chg_num and chg_num < 0 else " "

    lines.append("")
    lines.append(f"  {C.AMBER}{C.BOLD}{symbol}{C.RESET}  {C.GRAY}{name}{C.RESET}")
    lines.append(f"  {C.DKGRAY}{'═' * (w - 4)}{C.RESET}")
    lines.append("")
    lines.append(f"  {C.WHITE}{C.BOLD}Last Price{C.RESET}          {C.WHITE}{C.BOLD}{fmt_price(price)}{C.RESET}  {chg_color}{arrow} {fmt_price(change)} ({fmt_pct(chg_pct)}){C.RESET}")
    lines.append("")

    # Two-column layout
    left_col = [
        ("Open",           fmt_price(data.get("open"))),
        ("Previous Close", fmt_price(data.get("previousClose"))),
        ("Day Range",      f"{fmt_price(data.get('dayLow'))} - {fmt_price(data.get('dayHigh'))}"),
        ("52 Week Range",  f"{fmt_price(data.get('yearLow'))} - {fmt_price(data.get('yearHigh'))}"),
        ("Volume",         fmt_large(data.get("volume"))),
        ("Avg Volume",     fmt_large(data.get("avgVolume"))),
    ]
    right_col = [
        ("Market Cap",     fmt_large(data.get("marketCap"))),
        ("P/E Ratio",      fmt_num(data.get("pe"))),
        ("Forward P/E",    fmt_num(data.get("forwardPE"))),
        ("EPS",            fmt_price(data.get("eps"))),
        ("Dividend Yield", fmt_pct(data.get("dividendYield", 0) * 100) if data.get("dividendYield") else "N/A"),
        ("Beta",           fmt_num(data.get("beta"))),
    ]

    lines.append(f"  {C.AMBER}{'─' * (w - 4)}{C.RESET}")
    max_rows = max(len(left_col), len(right_col))
    half = (w - 6) // 2

    for i in range(max_rows):
        left_str = ""
        right_str = ""
        if i < len(left_col):
            label, val = left_col[i]
            left_str = f"{C.GRAY}{pad(label, 18)}{C.WHITE}{val}"
        if i < len(right_col):
            label, val = right_col[i]
            right_str = f"{C.GRAY}{pad(label, 18)}{C.WHITE}{val}"
        lines.append(f"  {pad(left_str, half)} {C.DKGRAY}│{C.RESET} {right_str}{C.RESET}")

    lines.append("")
    lines.append(f"  {C.DKGRAY}Source: Yahoo Finance  │  Exchange: {data.get('exchange', 'N/A')}{C.RESET}")

    return render_page(lines, security=f"{symbol} Equity", page_name="QR", width=w)


# ═══════════════════════════════════════════════════════════════════════════════
# GP - Price Graph
# ═══════════════════════════════════════════════════════════════════════════════

def screen_graph(symbol, width, period="6M"):
    """GP - ASCII price chart."""
    lines = []
    w = width

    lines.append(draw_header_bar(f" {symbol} Equity  GP  Price Graph ({period})", w, bg=C.BG_AMBER, fg="\033[38;5;0m"))

    # Map period strings to yfinance period codes
    period_map = {
        "1W": "5d", "1M": "1mo", "3M": "3mo", "6M": "6mo",
        "1Y": "1y", "2Y": "2y", "5Y": "5y",
    }
    yf_period = period_map.get(period.upper(), "6mo")

    show_loading(f"Fetching price history for {symbol}", w)
    try:
        history = api.get_history(symbol, period=yf_period)
    except Exception:
        history = []
    clear_loading(w)

    # Build data points from structured data
    data_points = []
    for record in history:
        date = record.get("date", "")
        close = record.get("close")
        if date and close is not None:
            data_points.append((date, close))

    if data_points:
        # Determine color based on trend
        first_val = data_points[0][1]
        last_val = data_points[-1][1]
        chart_color = C.GREEN if last_val >= first_val else C.RED

        chart_lines = render_ascii_chart(
            data_points,
            width=w - 4,
            height=min(22, max(12, (w // 6))),
            title=f"{symbol}  {period}  Close Price (USD)",
            color=chart_color
        )
        lines.append("")
        lines.extend([f"  {l}" for l in chart_lines])
    else:
        lines.append("")
        lines.append(f"  {C.RED}No price data available for {symbol} ({period}).{C.RESET}")
        lines.append(f"  {C.GRAY}Verify the ticker symbol and try again.{C.RESET}")

    lines.append("")
    lines.append(f"  {C.DKGRAY}Period: {period}  │  Source: Yahoo Finance{C.RESET}")

    return render_page(lines, security=f"{symbol} Equity", page_name="GP", width=w)


# ═══════════════════════════════════════════════════════════════════════════════
# FA - Financial Analysis
# ═══════════════════════════════════════════════════════════════════════════════

def screen_financials(symbol, width):
    """FA - Financial statements analysis."""
    lines = []
    w = width

    lines.append(draw_header_bar(f" {symbol} Equity  FA  Financial Analysis", w, bg=C.BG_AMBER, fg="\033[38;5;0m"))

    show_loading(f"Fetching financials for {symbol}", w)
    try:
        fin_data = api.get_financials(symbol)
    except Exception:
        fin_data = {}
    clear_loading(w)

    if not fin_data:
        lines.append("")
        lines.append(f"  {C.RED}No financial data available for {symbol}.{C.RESET}")
        return render_page(lines, security=f"{symbol} Equity", page_name="FA", width=w)

    # Helper to build a financial table from a quarterly dict
    def _build_fin_table(section_data, title, metrics_display):
        """Build a financial table section.
        section_data: {period_date: {metric: value, ...}, ...}
        metrics_display: [(metric_key, display_name), ...]
        """
        section_lines = []
        if not section_data:
            section_lines.append(f"  {C.GRAY}No {title.lower()} data available.{C.RESET}")
            return section_lines

        # Get periods (sorted newest first), limit to 4
        periods = sorted(section_data.keys(), reverse=True)[:4]
        if not periods:
            return section_lines

        # Format period headers (e.g., "2025-03-31" -> "Q1 2025")
        period_headers = []
        for p in periods:
            try:
                dt = datetime.strptime(p[:10], "%Y-%m-%d")
                q = (dt.month - 1) // 3 + 1
                period_headers.append(f"Q{q} {dt.year}")
            except ValueError:
                period_headers.append(p[:10])

        headers = ["Metric"] + period_headers
        rows = []
        for metric_key, display_name in metrics_display:
            row = [display_name]
            for p in periods:
                val = section_data.get(p, {}).get(metric_key)
                row.append(fmt_large(val) if val is not None else "N/A")
            rows.append(row)

        col_w = max(12, (w - 30) // len(periods))
        col_widths = [26] + [col_w] * len(periods)
        aligns = ['left'] + ['right'] * len(periods)
        tbl = render_table(headers, rows, col_widths=col_widths, align=aligns)
        section_lines.extend(tbl)
        return section_lines

    # Income Statement
    income = fin_data.get("income_quarterly", {})
    income_metrics = [
        ("Total Revenue", "Revenue"),
        ("Gross Profit", "Gross Profit"),
        ("Operating Income", "Operating Income"),
        ("Net Income", "Net Income"),
        ("Basic EPS", "EPS"),
        ("EBITDA", "EBITDA"),
        ("Operating Expense", "Operating Expenses"),
    ]
    lines.append("")
    lines.append(f"  {C.AMBER}{C.BOLD}INCOME STATEMENT{C.RESET}  {C.GRAY}(Last 4 Quarters, USD){C.RESET}")
    lines.append(f"  {C.AMBER}{'─' * (w - 4)}{C.RESET}")
    lines.extend(_build_fin_table(income, "income statement", income_metrics))
    lines.append("")

    # Balance Sheet
    balance = fin_data.get("balance_quarterly", {})
    balance_metrics = [
        ("Total Assets", "Total Assets"),
        ("Total Liabilities Net Minority Interest", "Total Liabilities"),
        ("Stockholders Equity", "Stockholders' Equity"),
        ("Cash And Cash Equivalents", "Cash & Equivalents"),
        ("Total Debt", "Total Debt"),
    ]
    lines.append(f"  {C.AMBER}{C.BOLD}BALANCE SHEET{C.RESET}")
    lines.append(f"  {C.AMBER}{'─' * (w - 4)}{C.RESET}")
    lines.extend(_build_fin_table(balance, "balance sheet", balance_metrics))
    lines.append("")

    # Cash Flow
    cashflow = fin_data.get("cashflow_quarterly", {})
    cashflow_metrics = [
        ("Operating Cash Flow", "Operating CF"),
        ("Capital Expenditure", "Capital Expenditure"),
        ("Free Cash Flow", "Free Cash Flow"),
    ]
    lines.append(f"  {C.AMBER}{C.BOLD}CASH FLOW{C.RESET}")
    lines.append(f"  {C.AMBER}{'─' * (w - 4)}{C.RESET}")
    lines.extend(_build_fin_table(cashflow, "cash flow", cashflow_metrics))

    lines.append("")
    lines.append(f"  {C.DKGRAY}Source: Yahoo Finance{C.RESET}")

    return render_page(lines, security=f"{symbol} Equity", page_name="FA", width=w)


# ═══════════════════════════════════════════════════════════════════════════════
# DES - Security Description
# ═══════════════════════════════════════════════════════════════════════════════

def screen_description(symbol, width):
    """DES - Company profile / description."""
    lines = []
    w = width

    lines.append(draw_header_bar(f" {symbol} Equity  DES  Description", w, bg=C.BG_AMBER, fg="\033[38;5;0m"))

    show_loading(f"Fetching profile for {symbol}", w)
    try:
        profile = api.get_company_profile(symbol)
    except Exception:
        profile = None
    clear_loading(w)

    if not profile:
        lines.append("")
        lines.append(f"  {C.RED}No profile data available for {symbol}.{C.RESET}")
        return render_page(lines, security=f"{symbol} Equity", page_name="DES", width=w)

    lines.append("")
    lines.append(f"  {C.AMBER}{C.BOLD}COMPANY DESCRIPTION{C.RESET}")
    lines.append(f"  {C.AMBER}{'═' * (w - 4)}{C.RESET}")
    lines.append("")

    # Company info fields
    fields = [
        ("Company Name", profile.get("name", "N/A")),
        ("Sector", profile.get("sector", "N/A")),
        ("Industry", profile.get("industry", "N/A")),
        ("Exchange", profile.get("exchange", "N/A")),
        ("Country", profile.get("country", "N/A")),
        ("City/State", f"{profile.get('city', '')}, {profile.get('state', '')}"),
        ("CEO", profile.get("ceo", "N/A")),
        ("Employees", fmt_num(profile.get("employees"), decimals=0) if profile.get("employees") else "N/A"),
        ("Website", profile.get("website", "N/A")),
        ("Phone", profile.get("phone", "N/A")),
    ]

    for label, val in fields:
        lines.append(f"  {C.GRAY}{pad(label, 22)}{C.WHITE}{val}{C.RESET}")

    # Description text with word wrapping
    desc = profile.get("description", "")
    if desc and desc != "N/A":
        lines.append("")
        lines.append(f"  {C.AMBER}{C.BOLD}BUSINESS SUMMARY{C.RESET}")
        lines.append(f"  {C.AMBER}{'─' * (w - 4)}{C.RESET}")
        words = desc.split()
        current_line = "  "
        for word in words:
            if len(current_line) + len(word) + 1 > w - 4:
                lines.append(f"{C.LTBLUE}{current_line}{C.RESET}")
                current_line = "  " + word
            else:
                current_line += " " + word if current_line.strip() else "  " + word
        if current_line.strip():
            lines.append(f"{C.LTBLUE}{current_line}{C.RESET}")

    lines.append("")
    lines.append(f"  {C.DKGRAY}Source: Yahoo Finance{C.RESET}")

    return render_page(lines, security=f"{symbol} Equity", page_name="DES", width=w)


# ═══════════════════════════════════════════════════════════════════════════════
# COMP - Comparable Companies
# ═══════════════════════════════════════════════════════════════════════════════

def screen_comps(symbol, width):
    """COMP - Peer / comparable companies."""
    lines = []
    w = width

    lines.append(draw_header_bar(f" {symbol} Equity  COMP  Comparable Companies", w, bg=C.BG_AMBER, fg="\033[38;5;0m"))

    show_loading(f"Finding peers for {symbol}", w)
    try:
        peers_data = api.get_peers(symbol)
    except Exception:
        peers_data = None
    clear_loading(w)

    lines.append("")
    lines.append(f"  {C.AMBER}{C.BOLD}PEER COMPANIES{C.RESET}")
    lines.append(f"  {C.AMBER}{'─' * (w - 4)}{C.RESET}")
    lines.append("")

    peer_symbols = []
    if isinstance(peers_data, list):
        peer_symbols = peers_data[:10]
    elif isinstance(peers_data, dict):
        peer_symbols = peers_data.get("symbols", [])
        if not peer_symbols:
            sector = peers_data.get("sector", "N/A")
            industry = peers_data.get("industry", "N/A")
            lines.append(f"  {C.GRAY}Sector: {C.WHITE}{sector}{C.RESET}")
            lines.append(f"  {C.GRAY}Industry: {C.WHITE}{industry}{C.RESET}")
            lines.append("")
            lines.append(f"  {C.YELLOW}Peer list requires Finnhub API key.{C.RESET}")
            lines.append(f"  {C.GRAY}Set FINNHUB_API_KEY for detailed peer comparisons.{C.RESET}")
            lines.append("")
            lines.append(f"  {C.DKGRAY}Source: Yahoo Finance{C.RESET}")
            return render_page(lines, security=f"{symbol} Equity", page_name="COMP", width=w)

    if peer_symbols:
        # Fetch quotes for each peer to build comparison table
        show_loading("Fetching peer data", w)
        headers = ["Symbol", "Price", "Change%", "Mkt Cap", "P/E"]
        rows = []
        for peer in peer_symbols:
            try:
                pq = api.get_quote(peer)
                if pq:
                    rows.append([
                        peer,
                        fmt_price(pq.get("price")),
                        fmt_pct(pq.get("changePercent")),
                        fmt_large(pq.get("marketCap")),
                        fmt_num(pq.get("pe")),
                    ])
            except Exception:
                rows.append([peer, "N/A", "N/A", "N/A", "N/A"])
        clear_loading(w)

        if rows:
            tbl = render_table(headers, rows,
                              col_widths=[10, 12, 12, 14, 10],
                              align=['left', 'right', 'right', 'right', 'right'],
                              highlight_cols={2: lambda v: C.up_down(clean_num(v))})
            lines.extend(tbl)
        else:
            lines.append(f"  {C.GRAY}No peer data available.{C.RESET}")
    else:
        lines.append(f"  {C.GRAY}No peer data available for {symbol}.{C.RESET}")

    lines.append("")
    lines.append(f"  {C.DKGRAY}Source: Finnhub + Yahoo Finance{C.RESET}")

    return render_page(lines, security=f"{symbol} Equity", page_name="COMP", width=w)


# ═══════════════════════════════════════════════════════════════════════════════
# ERN - Earnings
# ═══════════════════════════════════════════════════════════════════════════════

def screen_earnings(symbol, width):
    """ERN - Earnings analysis."""
    lines = []
    w = width

    lines.append(draw_header_bar(f" {symbol} Equity  ERN  Earnings Analysis", w, bg=C.BG_AMBER, fg="\033[38;5;0m"))

    show_loading(f"Fetching earnings for {symbol}", w)
    try:
        earnings = api.get_earnings(symbol, limit=8)
    except Exception:
        earnings = []
    clear_loading(w)

    lines.append("")
    lines.append(f"  {C.AMBER}{C.BOLD}EARNINGS HISTORY{C.RESET}  {C.GRAY}(EPS Actual vs Estimate){C.RESET}")
    lines.append(f"  {C.AMBER}{'─' * (w - 4)}{C.RESET}")
    lines.append("")

    if earnings:
        headers = ["Quarter", "EPS Est", "EPS Actual", "Difference", "Surprise%"]
        rows = []
        eps_values = []
        for e in earnings:
            est = e.get("epsEstimate")
            act = e.get("epsActual")
            diff = e.get("epsDifference")
            surprise = e.get("surprisePercent")

            s_str = fmt_pct(surprise * 100) if surprise is not None else "N/A"

            rows.append([
                e.get("quarter", "N/A"),
                fmt_price(est),
                fmt_price(act),
                fmt_price(diff),
                s_str,
            ])
            if act is not None:
                eps_values.append(act)

        tbl = render_table(headers, rows,
                          col_widths=[16, 12, 12, 12, 12],
                          align=['left', 'right', 'right', 'right', 'right'],
                          highlight_cols={
                              3: lambda v: C.GREEN if clean_num(v) is not None and clean_num(v) > 0 else C.RED if clean_num(v) is not None and clean_num(v) < 0 else C.WHITE,
                              4: lambda v: C.GREEN if v.startswith('+') else C.RED if v.startswith('-') else C.WHITE,
                          })
        lines.extend(tbl)

        # EPS sparkline
        if eps_values:
            lines.append("")
            spark = sparkline(eps_values, width=min(30, len(eps_values) * 3))
            trend_color = C.GREEN if len(eps_values) >= 2 and eps_values[-1] >= eps_values[0] else C.RED
            lines.append(f"  {C.GRAY}EPS Trend: {trend_color}{spark}{C.RESET}")
    else:
        lines.append(f"  {C.GRAY}No earnings data available for {symbol}.{C.RESET}")

    lines.append("")
    lines.append(f"  {C.DKGRAY}Source: Yahoo Finance{C.RESET}")

    return render_page(lines, security=f"{symbol} Equity", page_name="ERN", width=w)


# ═══════════════════════════════════════════════════════════════════════════════
# MOV - Market Movers (dedicated screen, no longer aliases TOP)
# ═══════════════════════════════════════════════════════════════════════════════

def screen_movers(width):
    """MOV - Market movers (gainers, losers, active) - dedicated screen."""
    lines = []
    w = width

    lines.append(draw_header_bar(" MARKET MOVERS  ─  Gainers / Losers / Most Active", w, bg=C.BG_AMBER, fg="\033[38;5;0m"))

    show_loading("Fetching market movers", w)
    try:
        movers = api.get_market_movers()
    except Exception:
        movers = {}
    clear_loading(w)

    if not movers:
        lines.append("")
        lines.append(f"  {C.RED}Could not fetch market movers. Check your connection.{C.RESET}")
        return render_page(lines, security="", page_name="MOV", width=w)

    for section, title, color in [
        ("gainers", "▲ TOP GAINERS", C.GREEN),
        ("losers", "▼ TOP LOSERS", C.RED),
        ("active", "◆ MOST ACTIVE", C.CYAN),
    ]:
        items = movers.get(section, [])
        lines.append("")
        lines.append(f"  {color}{C.BOLD}{title}{C.RESET}")
        lines.append(f"  {C.DKGRAY}{'─' * (w - 4)}{C.RESET}")

        if items:
            headers = ["Symbol", "Price", "Change", "Chg%", "Volume"]
            rows = []
            for g in items[:10]:
                rows.append([
                    g.get("symbol", "N/A"),
                    fmt_price(g.get("price")),
                    fmt_price(g.get("change")),
                    fmt_pct(g.get("changePercent")),
                    fmt_large(g.get("volume")),
                ])
            chg_color = C.GREEN if section == "gainers" else C.RED if section == "losers" else lambda v: C.up_down(clean_num(v))
            tbl = render_table(headers, rows,
                              col_widths=[10, 12, 12, 12, 14],
                              align=['left', 'right', 'right', 'right', 'right'],
                              highlight_cols={2: lambda v: chg_color if isinstance(chg_color, str) else chg_color(v),
                                            3: lambda v: chg_color if isinstance(chg_color, str) else chg_color(v)})
            lines.extend(tbl)
        else:
            lines.append(f"  {C.GRAY}No data available.{C.RESET}")

    lines.append("")
    lines.append(f"  {C.DKGRAY}Source: Yahoo Finance  │  Based on major US equities{C.RESET}")

    return render_page(lines, security="", page_name="MOV", width=w)


# ═══════════════════════════════════════════════════════════════════════════════
# SENT - Market Sentiment
# ═══════════════════════════════════════════════════════════════════════════════

def screen_sentiment(width):
    """SENT - Market sentiment overview."""
    lines = []
    w = width

    lines.append(draw_header_bar(" MARKET SENTIMENT ANALYSIS", w, bg=C.BG_AMBER, fg="\033[38;5;0m"))

    show_loading("Analyzing market sentiment", w)
    try:
        sentiment_data = api.get_market_sentiment()
    except Exception:
        sentiment_data = None
    clear_loading(w)

    lines.append("")
    lines.append(f"  {C.AMBER}{C.BOLD}MARKET NEWS & SENTIMENT{C.RESET}")
    lines.append(f"  {C.AMBER}{'═' * (w - 4)}{C.RESET}")
    lines.append("")

    if sentiment_data:
        for item in sentiment_data:
            headline = item.get("headline", "")
            source = item.get("source", "")
            dt = item.get("datetime", "")
            summary = item.get("summary", "")

            lines.append(f"  {C.WHITE}{C.BOLD}{headline[:w-4]}{C.RESET}")
            lines.append(f"    {C.DKGRAY}{source}  │  {dt}{C.RESET}")
            if summary:
                # Wrap summary text
                words = summary.split()
                current_line = "    "
                for word in words:
                    if len(current_line) + len(word) + 1 > w - 4:
                        lines.append(f"{C.GRAY}{current_line}{C.RESET}")
                        current_line = "    " + word
                    else:
                        current_line += " " + word if current_line.strip() else "    " + word
                if current_line.strip():
                    lines.append(f"{C.GRAY}{current_line}{C.RESET}")
            lines.append("")
    else:
        lines.append(f"  {C.YELLOW}Market sentiment requires a Finnhub API key (free).{C.RESET}")
        lines.append(f"  {C.GRAY}Get your free key at: https://finnhub.io{C.RESET}")
        lines.append(f"  {C.GRAY}Then run: export FINNHUB_API_KEY=\"your-key\"{C.RESET}")
        lines.append("")
        # Show market movers as fallback indicator
        lines.append(f"  {C.AMBER}{C.BOLD}MARKET DIRECTION (from movers){C.RESET}")
        lines.append(f"  {C.AMBER}{'─' * (w - 4)}{C.RESET}")
        try:
            movers = api.get_market_movers()
            if movers:
                gainers = movers.get("gainers", [])
                losers = movers.get("losers", [])
                if gainers and losers:
                    avg_gain = sum(g.get("changePercent", 0) for g in gainers[:5]) / max(len(gainers[:5]), 1)
                    avg_loss = sum(g.get("changePercent", 0) for g in losers[:5]) / max(len(losers[:5]), 1)
                    if avg_gain > abs(avg_loss):
                        lines.append(f"  {C.GREEN}{C.BOLD}Leaning BULLISH{C.RESET}  {C.GRAY}(Avg gainer: {fmt_pct(avg_gain)}, Avg loser: {fmt_pct(avg_loss)}){C.RESET}")
                    else:
                        lines.append(f"  {C.RED}{C.BOLD}Leaning BEARISH{C.RESET}  {C.GRAY}(Avg gainer: {fmt_pct(avg_gain)}, Avg loser: {fmt_pct(avg_loss)}){C.RESET}")
        except Exception:
            pass

    lines.append("")
    lines.append(f"  {C.DKGRAY}Source: Finnhub{C.RESET}")

    return render_page(lines, security="", page_name="SENT", width=w)


# ═══════════════════════════════════════════════════════════════════════════════
# BSNT - Bull/Bear Ticker Sentiment
# ═══════════════════════════════════════════════════════════════════════════════

def screen_ticker_sentiment(symbol, width):
    """BSNT - Bull/bear analysis for a specific ticker."""
    lines = []
    w = width

    lines.append(draw_header_bar(f" {symbol} Equity  BSNT  Bull/Bear Analysis", w, bg=C.BG_AMBER, fg="\033[38;5;0m"))

    show_loading(f"Analyzing sentiment for {symbol}", w)
    try:
        sent_data = api.get_ticker_sentiment(symbol)
    except Exception:
        sent_data = None

    # Also get yfinance recommendations as fallback/supplement
    try:
        rec_data = api.get_recommendations(symbol)
    except Exception:
        rec_data = {"recommendations": [], "summary": {}}
    clear_loading(w)

    lines.append("")
    lines.append(f"  {C.AMBER}{C.BOLD}BULL vs BEAR ANALYSIS: {symbol}{C.RESET}")
    lines.append(f"  {C.AMBER}{'═' * (w - 4)}{C.RESET}")
    lines.append("")

    # Analyst consensus from yfinance
    summary = rec_data.get("summary", {})
    rec_key = summary.get("recommendationKey", "N/A")
    rec_mean = summary.get("recommendationMean")
    num_analysts = summary.get("numberOfAnalysts")

    if rec_key != "N/A":
        if rec_key in ("buy", "strongBuy", "strong_buy"):
            rec_color = C.GREEN
        elif rec_key in ("sell", "strongSell", "strong_sell"):
            rec_color = C.RED
        else:
            rec_color = C.YELLOW
        lines.append(f"  {C.WHITE}Analyst Consensus: {rec_color}{C.BOLD}{rec_key.upper()}{C.RESET}  {C.GRAY}(Mean: {fmt_num(rec_mean)}/5.0, Analysts: {_fmt_val(num_analysts)}){C.RESET}")

    # Price targets
    target_mean = summary.get("targetMeanPrice")
    target_high = summary.get("targetHighPrice")
    target_low = summary.get("targetLowPrice")
    if target_mean:
        lines.append(f"  {C.WHITE}Price Target: {C.RED}{fmt_price(target_low)}{C.GRAY} ── {C.YELLOW}{fmt_price(target_mean)}{C.GRAY} ── {C.GREEN}{fmt_price(target_high)}{C.RESET}")
    lines.append("")

    # Finnhub recommendation trends
    if sent_data:
        recs = sent_data.get("recommendations", [])
        if recs:
            lines.append(f"  {C.AMBER}{C.BOLD}RECOMMENDATION TRENDS{C.RESET}")
            lines.append(f"  {C.AMBER}{'─' * (w - 4)}{C.RESET}")
            headers = ["Period", "Strong Buy", "Buy", "Hold", "Sell", "Strong Sell"]
            rows = []
            for r in recs[:4]:
                rows.append([
                    r.get("period", "N/A"),
                    str(r.get("strongBuy", 0)),
                    str(r.get("buy", 0)),
                    str(r.get("hold", 0)),
                    str(r.get("sell", 0)),
                    str(r.get("strongSell", 0)),
                ])
            tbl = render_table(headers, rows,
                              col_widths=[12, 12, 10, 10, 10, 12],
                              align=['left', 'right', 'right', 'right', 'right', 'right'],
                              highlight_cols={
                                  1: lambda v: C.GREEN,
                                  2: lambda v: C.LTGREEN,
                                  3: lambda v: C.YELLOW,
                                  4: lambda v: C.RED,
                                  5: lambda v: C.RED,
                              })
            lines.extend(tbl)
            lines.append("")

        # Recent news
        news = sent_data.get("news", [])
        if news:
            lines.append(f"  {C.AMBER}{C.BOLD}RECENT NEWS{C.RESET}")
            lines.append(f"  {C.AMBER}{'─' * (w - 4)}{C.RESET}")
            for item in news[:8]:
                headline = item.get("headline", "")[:w-20]
                source = item.get("source", "")
                dt = item.get("datetime", "")
                lines.append(f"  {C.WHITE}{headline}{C.RESET}")
                lines.append(f"    {C.DKGRAY}{source}  {dt}{C.RESET}")
            lines.append("")
    else:
        if not summary.get("recommendationKey") or summary.get("recommendationKey") == "N/A":
            lines.append(f"  {C.YELLOW}Set FINNHUB_API_KEY for detailed sentiment analysis.{C.RESET}")
            lines.append(f"  {C.GRAY}Get your free key at: https://finnhub.io{C.RESET}")

    lines.append("")
    lines.append(f"  {C.DKGRAY}Source: Yahoo Finance + Finnhub{C.RESET}")

    return render_page(lines, security=f"{symbol} Equity", page_name="BSNT", width=w)


# ═══════════════════════════════════════════════════════════════════════════════
# PORT - Portfolio / Watchlist (Local JSON)
# ═══════════════════════════════════════════════════════════════════════════════

def screen_portfolio(width, args=None):
    """PORT - User portfolio/watchlist backed by local JSON file."""
    lines = []
    w = width
    args = args or []

    # Handle sub-commands first
    if len(args) >= 2 and args[0] in ("ADD", "+"):
        symbol = args[1].upper()
        api.add_to_watchlist(symbol)
        lines.append(f"  {C.GREEN}Added {symbol} to watchlist.{C.RESET}")
        lines.append("")
    elif len(args) >= 2 and args[0] in ("DEL", "RM", "REMOVE", "-"):
        symbol = args[1].upper()
        api.remove_from_watchlist(symbol)
        lines.append(f"  {C.YELLOW}Removed {symbol} from watchlist.{C.RESET}")
        lines.append("")

    lines.append(draw_header_bar(" PORTFOLIO / WATCHLIST", w, bg=C.BG_AMBER, fg="\033[38;5;0m"))

    show_loading("Fetching watchlist quotes", w)
    try:
        watchlist = api.get_watchlist_with_quotes()
    except Exception:
        watchlist = []
    clear_loading(w)

    lines.append("")

    if not watchlist:
        lines.append(f"  {C.YELLOW}Your watchlist is empty.{C.RESET}")
        lines.append("")
        lines.append(f"  {C.GRAY}Add symbols with:{C.RESET}")
        lines.append(f"  {C.CYAN}  PORT ADD AAPL{C.RESET}")
        lines.append(f"  {C.CYAN}  PORT ADD TSLA{C.RESET}")
        lines.append(f"  {C.CYAN}  PORT ADD NVDA{C.RESET}")
    else:
        lines.append(f"  {C.AMBER}{C.BOLD}YOUR WATCHLIST{C.RESET}  {C.GRAY}({len(watchlist)} symbols){C.RESET}")
        lines.append(f"  {C.AMBER}{'═' * (w - 4)}{C.RESET}")

        headers = ["Symbol", "Name", "Price", "Change", "Chg%", "Day Range"]
        rows = []
        for q in watchlist:
            if q.get("error"):
                rows.append([q.get("symbol", "?"), "Error", "N/A", "N/A", "N/A", "N/A"])
            else:
                name = q.get("name", "N/A")
                if len(name) > 20:
                    name = name[:18] + ".."
                rows.append([
                    q.get("symbol", "N/A"),
                    name,
                    fmt_price(q.get("price")),
                    fmt_price(q.get("change")),
                    fmt_pct(q.get("changePercent")),
                    f"{fmt_price(q.get('dayLow'))} - {fmt_price(q.get('dayHigh'))}",
                ])
        tbl = render_table(headers, rows,
                          col_widths=[8, 22, 10, 10, 10, 24],
                          align=['left', 'left', 'right', 'right', 'right', 'center'],
                          highlight_cols={
                              3: lambda v: C.up_down(clean_num(v)),
                              4: lambda v: C.up_down(clean_num(v)),
                          })
        lines.extend(tbl)

    lines.append("")
    lines.append(f"  {C.DKGRAY}Commands: PORT ADD <SYM>  │  PORT DEL <SYM>  │  Data: Yahoo Finance{C.RESET}")

    return render_page(lines, security="", page_name="PORT", width=w)


# ═══════════════════════════════════════════════════════════════════════════════
# HLDS - Holdings
# ═══════════════════════════════════════════════════════════════════════════════

def screen_holdings(symbol, width):
    """HLDS - Holdings analysis."""
    lines = []
    w = width

    lines.append(draw_header_bar(f" {symbol}  HLDS  Holdings Analysis", w, bg=C.BG_AMBER, fg="\033[38;5;0m"))

    show_loading(f"Fetching holdings for {symbol}", w)
    try:
        holders = api.get_holders(symbol)
    except Exception:
        holders = {}
    clear_loading(w)

    lines.append("")
    lines.append(f"  {C.AMBER}{C.BOLD}HOLDINGS ANALYSIS{C.RESET}")
    lines.append(f"  {C.AMBER}{'═' * (w - 4)}{C.RESET}")
    lines.append("")

    if not holders:
        lines.append(f"  {C.GRAY}No holdings data available for {symbol}.{C.RESET}")
        lines.append("")
        lines.append(f"  {C.DKGRAY}Source: Yahoo Finance{C.RESET}")
        return render_page(lines, security=f"{symbol}", page_name="HLDS", width=w)

    # Major Holders
    major = holders.get("major", [])
    if major:
        lines.append(f"  {C.AMBER}{C.BOLD}MAJOR HOLDERS{C.RESET}")
        lines.append(f"  {C.AMBER}{'─' * (w - 4)}{C.RESET}")
        for item in major:
            val = item.get("value", "N/A")
            label = item.get("label", "N/A")
            lines.append(f"  {C.WHITE}{pad(str(val), 20)}{C.GRAY}{label}{C.RESET}")
        lines.append("")

    # Institutional Holders
    inst = holders.get("institutional", [])
    if inst:
        lines.append(f"  {C.AMBER}{C.BOLD}TOP INSTITUTIONAL HOLDERS{C.RESET}")
        lines.append(f"  {C.AMBER}{'─' * (w - 4)}{C.RESET}")
        headers = ["Holder", "Shares", "Value", "% Out"]
        rows = []
        for h in inst[:10]:
            holder_name = h.get("holder", "N/A")
            if len(holder_name) > 30:
                holder_name = holder_name[:28] + ".."
            rows.append([
                holder_name,
                fmt_large(h.get("shares")),
                fmt_large(h.get("value")),
                fmt_pct(h.get("pctOut")) if h.get("pctOut") else "N/A",
            ])
        tbl = render_table(headers, rows,
                          col_widths=[32, 14, 14, 10],
                          align=['left', 'right', 'right', 'right'])
        lines.extend(tbl)
        lines.append("")

    # Mutual Fund Holders
    mf = holders.get("mutualFunds", [])
    if mf:
        lines.append(f"  {C.AMBER}{C.BOLD}TOP MUTUAL FUND HOLDERS{C.RESET}")
        lines.append(f"  {C.AMBER}{'─' * (w - 4)}{C.RESET}")
        headers = ["Fund", "Shares", "Value", "% Out"]
        rows = []
        for h in mf[:10]:
            holder_name = h.get("holder", "N/A")
            if len(holder_name) > 30:
                holder_name = holder_name[:28] + ".."
            rows.append([
                holder_name,
                fmt_large(h.get("shares")),
                fmt_large(h.get("value")),
                fmt_pct(h.get("pctOut")) if h.get("pctOut") else "N/A",
            ])
        tbl = render_table(headers, rows,
                          col_widths=[32, 14, 14, 10],
                          align=['left', 'right', 'right', 'right'])
        lines.extend(tbl)

    lines.append("")
    lines.append(f"  {C.DKGRAY}Source: Yahoo Finance{C.RESET}")

    return render_page(lines, security=f"{symbol}", page_name="HLDS", width=w)


# ═══════════════════════════════════════════════════════════════════════════════
# ANR - Analyst Recommendations (NEW)
# ═══════════════════════════════════════════════════════════════════════════════

def screen_analyst(symbol, width):
    """ANR - Analyst recommendations and price targets."""
    lines = []
    w = width

    lines.append(draw_header_bar(f" {symbol} Equity  ANR  Analyst Recommendations", w, bg=C.BG_AMBER, fg="\033[38;5;0m"))

    show_loading(f"Fetching analyst data for {symbol}", w)
    try:
        rec_data = api.get_recommendations(symbol)
    except Exception:
        rec_data = {"recommendations": [], "summary": {}}
    clear_loading(w)

    summary = rec_data.get("summary", {})
    recs = rec_data.get("recommendations", [])

    # Section 1: Consensus Summary
    lines.append("")
    lines.append(f"  {C.AMBER}{C.BOLD}CONSENSUS RECOMMENDATION{C.RESET}")
    lines.append(f"  {C.AMBER}{'═' * (w - 4)}{C.RESET}")
    lines.append("")

    rec_key = summary.get("recommendationKey", "N/A")
    rec_mean = summary.get("recommendationMean")
    num_analysts = summary.get("numberOfAnalysts")

    if rec_key in ("buy", "strongBuy", "strong_buy"):
        rec_color = C.GREEN
    elif rec_key in ("sell", "strongSell", "strong_sell"):
        rec_color = C.RED
    elif rec_key == "N/A":
        rec_color = C.GRAY
    else:
        rec_color = C.YELLOW

    lines.append(f"  {C.WHITE}Consensus: {rec_color}{C.BOLD}{rec_key.upper()}{C.RESET}  {C.GRAY}(Scale: 1.0 Strong Buy → 5.0 Sell){C.RESET}")
    if rec_mean:
        lines.append(f"  {C.WHITE}Mean Rating: {C.YELLOW}{fmt_num(rec_mean)}{C.RESET}")
    if num_analysts:
        lines.append(f"  {C.WHITE}Number of Analysts: {C.WHITE}{num_analysts}{C.RESET}")
    lines.append("")

    # Section 2: Price Targets
    target_mean = summary.get("targetMeanPrice")
    target_high = summary.get("targetHighPrice")
    target_low = summary.get("targetLowPrice")
    target_median = summary.get("targetMedianPrice")

    if target_mean or target_high or target_low:
        lines.append(f"  {C.AMBER}{C.BOLD}PRICE TARGETS{C.RESET}")
        lines.append(f"  {C.AMBER}{'─' * (w - 4)}{C.RESET}")
        lines.append(f"  {C.GRAY}{'Low':<14}{C.RED}{fmt_price(target_low)}{C.RESET}")
        if target_median:
            lines.append(f"  {C.GRAY}{'Median':<14}{C.WHITE}{fmt_price(target_median)}{C.RESET}")
        lines.append(f"  {C.GRAY}{'Mean':<14}{C.YELLOW}{fmt_price(target_mean)}{C.RESET}")
        lines.append(f"  {C.GRAY}{'High':<14}{C.GREEN}{fmt_price(target_high)}{C.RESET}")
        lines.append("")

    # Section 3: Recent Analyst Actions
    if recs:
        lines.append(f"  {C.AMBER}{C.BOLD}RECENT ANALYST ACTIONS{C.RESET}")
        lines.append(f"  {C.AMBER}{'─' * (w - 4)}{C.RESET}")
        headers = ["Date", "Firm", "Action", "Rating"]
        rows = []
        for r in recs[-15:]:
            firm = r.get("firm", "N/A")
            if len(firm) > 28:
                firm = firm[:26] + ".."
            rows.append([
                r.get("date", "N/A"),
                firm,
                r.get("action", "N/A"),
                r.get("toGrade", "N/A"),
            ])
        tbl = render_table(headers, rows,
                          col_widths=[12, 30, 14, 18],
                          align=['left', 'left', 'left', 'left'])
        lines.extend(tbl)
    elif rec_key == "N/A":
        lines.append(f"  {C.GRAY}No analyst recommendations available for {symbol}.{C.RESET}")

    lines.append("")
    lines.append(f"  {C.DKGRAY}Source: Yahoo Finance{C.RESET}")

    return render_page(lines, security=f"{symbol} Equity", page_name="ANR", width=w)


# ═══════════════════════════════════════════════════════════════════════════════
# EST - Estimates & Forecasts (NEW)
# ═══════════════════════════════════════════════════════════════════════════════

def screen_estimates(symbol, width):
    """EST - Earnings and revenue estimates/forecasts."""
    lines = []
    w = width

    lines.append(draw_header_bar(f" {symbol} Equity  EST  Estimates & Forecasts", w, bg=C.BG_AMBER, fg="\033[38;5;0m"))

    show_loading(f"Fetching estimates for {symbol}", w)
    try:
        est_data = api.get_earnings_estimates(symbol)
    except Exception:
        est_data = {}
    clear_loading(w)

    if not est_data:
        lines.append("")
        lines.append(f"  {C.RED}No estimate data available for {symbol}.{C.RESET}")
        return render_page(lines, security=f"{symbol} Equity", page_name="EST", width=w)

    lines.append("")
    lines.append(f"  {C.AMBER}{C.BOLD}EARNINGS ESTIMATES{C.RESET}")
    lines.append(f"  {C.AMBER}{'═' * (w - 4)}{C.RESET}")
    lines.append("")

    # Current vs Forward EPS/PE
    fields = [
        ("Trailing EPS", est_data.get("trailingEps"), fmt_price),
        ("Forward EPS", est_data.get("forwardEps"), fmt_price),
        ("Trailing P/E", est_data.get("trailingPE"), fmt_num),
        ("Forward P/E", est_data.get("forwardPE"), fmt_num),
        ("PEG Ratio", est_data.get("pegRatio"), fmt_num),
    ]

    for label, val, fmt_fn in fields:
        lines.append(f"  {C.GRAY}{pad(label, 20)}{C.WHITE}{fmt_fn(val)}{C.RESET}")

    lines.append("")

    # Growth rates
    lines.append(f"  {C.AMBER}{C.BOLD}GROWTH RATES{C.RESET}")
    lines.append(f"  {C.AMBER}{'─' * (w - 4)}{C.RESET}")

    eg = est_data.get("earningsGrowth")
    rg = est_data.get("revenueGrowth")
    if eg is not None:
        eg_color = C.GREEN if eg > 0 else C.RED
        lines.append(f"  {C.GRAY}{'Earnings Growth':<20}{eg_color}{fmt_pct(eg * 100)}{C.RESET}")
    else:
        lines.append(f"  {C.GRAY}{'Earnings Growth':<20}{C.WHITE}N/A{C.RESET}")
    if rg is not None:
        rg_color = C.GREEN if rg > 0 else C.RED
        lines.append(f"  {C.GRAY}{'Revenue Growth':<20}{rg_color}{fmt_pct(rg * 100)}{C.RESET}")
    else:
        lines.append(f"  {C.GRAY}{'Revenue Growth':<20}{C.WHITE}N/A{C.RESET}")

    # Price targets
    target_mean = est_data.get("targetMeanPrice")
    target_high = est_data.get("targetHighPrice")
    target_low = est_data.get("targetLowPrice")
    num_analysts = est_data.get("numberOfAnalysts")
    rec_key = est_data.get("recommendationKey", "N/A")

    if target_mean:
        lines.append("")
        lines.append(f"  {C.AMBER}{C.BOLD}ANALYST PRICE TARGETS{C.RESET}")
        lines.append(f"  {C.AMBER}{'─' * (w - 4)}{C.RESET}")
        lines.append(f"  {C.GRAY}{'Target Low':<20}{C.RED}{fmt_price(target_low)}{C.RESET}")
        lines.append(f"  {C.GRAY}{'Target Mean':<20}{C.YELLOW}{fmt_price(target_mean)}{C.RESET}")
        lines.append(f"  {C.GRAY}{'Target High':<20}{C.GREEN}{fmt_price(target_high)}{C.RESET}")
        if num_analysts:
            lines.append(f"  {C.GRAY}{'# Analysts':<20}{C.WHITE}{num_analysts}{C.RESET}")
        if rec_key and rec_key != "N/A":
            rec_color = C.GREEN if "buy" in rec_key.lower() else C.RED if "sell" in rec_key.lower() else C.YELLOW
            lines.append(f"  {C.GRAY}{'Recommendation':<20}{rec_color}{rec_key.upper()}{C.RESET}")

    # Recent earnings context
    try:
        earnings = api.get_earnings(symbol, limit=4)
    except Exception:
        earnings = []
    if earnings:
        lines.append("")
        lines.append(f"  {C.AMBER}{C.BOLD}RECENT EARNINGS (context){C.RESET}")
        lines.append(f"  {C.AMBER}{'─' * (w - 4)}{C.RESET}")
        headers = ["Quarter", "EPS Est", "EPS Actual", "Surprise%"]
        rows = []
        for e in earnings:
            surprise = e.get("surprisePercent")
            s_str = fmt_pct(surprise * 100) if surprise is not None else "N/A"
            rows.append([
                e.get("quarter", "N/A"),
                fmt_price(e.get("epsEstimate")),
                fmt_price(e.get("epsActual")),
                s_str,
            ])
        tbl = render_table(headers, rows,
                          col_widths=[16, 12, 12, 12],
                          align=['left', 'right', 'right', 'right'],
                          highlight_cols={3: lambda v: C.GREEN if v.startswith('+') else C.RED if v.startswith('-') else C.WHITE})
        lines.extend(tbl)

    lines.append("")
    lines.append(f"  {C.DKGRAY}Source: Yahoo Finance{C.RESET}")

    return render_page(lines, security=f"{symbol} Equity", page_name="EST", width=w)


# ═══════════════════════════════════════════════════════════════════════════════
# HELP - Function Directory
# ═══════════════════════════════════════════════════════════════════════════════

def screen_help(width):
    """HELP - Display available functions."""
    lines = []
    w = width

    lines.append(draw_header_bar(" BLOOMBERG TERMINAL  ─  FUNCTION DIRECTORY", w, bg=C.BG_AMBER, fg="\033[38;5;0m"))
    lines.append("")

    lines.append(f"  {C.AMBER}{C.BOLD}AVAILABLE FUNCTIONS{C.RESET}")
    lines.append(f"  {C.AMBER}{'═' * (w - 4)}{C.RESET}")
    lines.append("")
    lines.append(f"  {C.GRAY}Usage: <TICKER> <FUNCTION> or just <FUNCTION> for market-wide screens{C.RESET}")
    lines.append(f"  {C.GRAY}Example: AAPL QR  │  TSLA GP 1Y  │  TOP  │  SENT{C.RESET}")
    lines.append("")

    lines.append(f"  {C.YELLOW}{C.BOLD}{'Code':<8} {'Description':<40} {'Requires Ticker?':<18}{C.RESET}")
    lines.append(f"  {C.DKGRAY}{'─'*8} {'─'*40} {'─'*18}{C.RESET}")

    ticker_req = {
        "TOP": "No", "QR": "Yes", "GP": "Yes", "FA": "Yes",
        "DES": "Yes", "COMP": "Yes", "ANR": "Yes", "ERN": "Yes",
        "MOV": "No", "SENT": "No", "BSNT": "Yes", "PORT": "No",
        "HLDS": "Yes", "EST": "Yes", "LP": "No",
        "HELP": "No", "EXIT": "No",
    }

    for code, desc in FUNCTION_CODES.items():
        if code == "GRAB":
            continue  # Skip GRAB from help listing
        req = ticker_req.get(code, "No")
        color = C.CYAN if req == "Yes" else C.LTGREEN
        lines.append(f"  {C.ORANGE}{C.BOLD}{code:<8}{C.RESET} {C.WHITE}{desc:<40}{C.RESET} {color}{req:<18}{C.RESET}")

    lines.append("")
    lines.append(f"  {C.AMBER}{'─' * (w - 4)}{C.RESET}")
    lines.append(f"  {C.GRAY}Graph Periods: 1W, 1M, 3M, 6M (default), 1Y, 2Y, 5Y{C.RESET}")
    lines.append(f"  {C.GRAY}Watchlist: PORT ADD <SYM>  │  PORT DEL <SYM>{C.RESET}")
    lines.append(f"  {C.GRAY}Type EXIT or Ctrl+C to quit{C.RESET}")
    lines.append("")
    lines.append(f"  {C.DKGRAY}Powered by Yahoo Finance (yfinance) + Finnhub (optional){C.RESET}")

    return render_page(lines, security="", page_name="HELP", width=w)


# ═══════════════════════════════════════════════════════════════════════════════
# LP - Launchpad Multi-Panel Dashboard
# ═══════════════════════════════════════════════════════════════════════════════

def screen_launchpad(width, height=None):
    """LP - Launchpad: multi-panel Bloomberg-style tiled dashboard."""
    from concurrent.futures import ThreadPoolExecutor, as_completed
    from config import (
        LP_DEFAULT_CHART_TICKER, LP_INDEX_TICKERS,
        LP_SECTOR_TICKERS, LP_REFRESH_INTERVAL
    )
    import time

    w = width
    h = height or get_term_size()[1]

    # ── Parallel data fetching ──────────────────────────────────────────────

    def _fetch_indices():
        import yfinance as yf
        results = []
        for t in LP_INDEX_TICKERS:
            try:
                ticker = yf.Ticker(t)
                hist = ticker.history(period="5d")
                closes = hist["Close"].dropna().tolist()
                if len(closes) >= 2:
                    prev, curr = closes[-2], closes[-1]
                    chg = curr - prev
                    pct = (chg / prev * 100) if prev else 0
                    results.append({
                        "symbol": t, "price": round(curr, 2),
                        "change": round(chg, 2), "pct": round(pct, 2),
                        "history": closes,
                    })
            except Exception:
                continue
        return results

    def _fetch_sectors():
        import yfinance as yf
        results = []
        for sym, label in LP_SECTOR_TICKERS:
            try:
                ticker = yf.Ticker(sym)
                hist = ticker.history(period="2d")
                closes = hist["Close"].dropna()
                if len(closes) >= 2:
                    prev, curr = float(closes.iloc[-2]), float(closes.iloc[-1])
                    pct = ((curr - prev) / prev * 100) if prev else 0
                    results.append({"symbol": sym, "label": label, "pct": round(pct, 2)})
                else:
                    results.append({"symbol": sym, "label": label, "pct": 0.0})
            except Exception:
                results.append({"symbol": sym, "label": label, "pct": 0.0})
        return results

    def _fetch_chart():
        return api.get_history(LP_DEFAULT_CHART_TICKER, period="1mo")

    def _fetch_movers():
        return api.get_market_movers()

    def _fetch_watchlist():
        return api.get_watchlist_with_quotes()

    def _fetch_news():
        return api.get_market_sentiment()

    show_loading("Loading Launchpad", w)

    with ThreadPoolExecutor(max_workers=6) as executor:
        futures = {
            executor.submit(_fetch_indices): "indices",
            executor.submit(_fetch_sectors): "sectors",
            executor.submit(_fetch_chart): "chart",
            executor.submit(_fetch_movers): "movers",
            executor.submit(_fetch_watchlist): "watchlist",
            executor.submit(_fetch_news): "news",
        }
        results = {}
        for future in as_completed(futures):
            key = futures[future]
            try:
                results[key] = future.result()
            except Exception:
                results[key] = None

    clear_loading(w)

    # ── Panel builder helpers ───────────────────────────────────────────────

    def _make_panel(title, content_lines, pw, ph):
        """Wrap content in a double-line box panel of exact pw x ph."""
        lines = []
        inner = pw - 2

        # Top border with title
        title_vis = len(title) + 2  # space + title + space
        remaining = inner - title_vis
        left_bar = max(1, remaining // 2)
        right_bar = max(1, remaining - left_bar)
        lines.append(f"{C.AMBER}{B.TL}{B.H * left_bar}{C.RESET}{C.ORANGE}{C.BOLD} {title} {C.RESET}{C.AMBER}{B.H * right_bar}{B.TR}{C.RESET}")

        # Content rows
        for i in range(ph - 2):
            if i < len(content_lines):
                line = content_lines[i]
                vl = visible_len(line)
                if vl < inner:
                    line = line + ' ' * (inner - vl)
                lines.append(f"{C.AMBER}{B.V}{C.RESET}{line}{C.AMBER}{B.V}{C.RESET}")
            else:
                lines.append(f"{C.AMBER}{B.V}{C.RESET}{' ' * inner}{C.AMBER}{B.V}{C.RESET}")

        # Bottom border
        lines.append(f"{C.AMBER}{B.BL}{B.H * inner}{B.BR}{C.RESET}")
        return lines[:ph]

    # ── Panel: Major Indices ────────────────────────────────────────────────

    def _panel_indices(data, pw, ph):
        content = []
        idx_data = data or []
        for item in idx_data[:ph - 3]:
            sym = item["symbol"]
            price = f"{item['price']:>9.2f}"
            pct = item["pct"]
            chg_color = C.GREEN if pct >= 0 else C.RED
            arrow = "▲" if pct >= 0 else "▼"
            pct_str = f"{pct:+.2f}%"
            spark_w = max(6, pw - 38)
            spark = sparkline(item.get("history", []), width=spark_w)
            spark_color = C.GREEN if pct >= 0 else C.RED
            line = f" {C.AMBER}{sym:<8}{C.WHITE}{price} {chg_color}{arrow}{pct_str:<8}{spark_color}{spark}{C.RESET}"
            content.append(line)
        if not idx_data:
            content.append(f" {C.DKGRAY}Loading...{C.RESET}")
        return _make_panel("INDICES", content, pw, ph)

    # ── Panel: Sector Heatmap ───────────────────────────────────────────────

    def _panel_sectors(data, pw, ph):
        content = []
        sectors = data or []
        inner = pw - 4
        # Two-column layout for sectors
        for i in range(0, len(sectors), 2):
            col_w = inner // 2
            left = sectors[i] if i < len(sectors) else None
            right = sectors[i + 1] if i + 1 < len(sectors) else None
            parts = []
            for s in [left, right]:
                if s:
                    pct = s["pct"]
                    if pct > 2.0:
                        color = f"{C.GREEN}{C.BOLD}"
                    elif pct > 0.5:
                        color = C.GREEN
                    elif pct > 0:
                        color = C.LTGREEN
                    elif pct > -0.5:
                        color = C.GRAY
                    elif pct > -2.0:
                        color = C.RED
                    else:
                        color = f"{C.RED}{C.BOLD}"
                    entry = f" {C.WHITE}{s['label']:<8}{color}{pct:>+6.2f}%{C.RESET}"
                    vl = visible_len(entry)
                    if vl < col_w:
                        entry += ' ' * (col_w - vl)
                    parts.append(entry)
                else:
                    parts.append(' ' * col_w)
            content.append(''.join(parts))
        if not sectors:
            content.append(f" {C.DKGRAY}Loading...{C.RESET}")
        return _make_panel("SECTORS", content, pw, ph)

    # ── Panel: Clock / Market Status ────────────────────────────────────────

    def _panel_clock(pw, ph):
        content = []
        now = datetime.now()
        try:
            from zoneinfo import ZoneInfo
            now_et = datetime.now(ZoneInfo("America/New_York"))
        except (ImportError, Exception):
            from datetime import timezone, timedelta
            ET = timezone(timedelta(hours=-5))
            now_et = datetime.now(ET)

        time_str = now_et.strftime("%H:%M:%S")
        date_str = now_et.strftime("%a %b %d")
        weekday = now_et.weekday()
        t = now_et.hour * 60 + now_et.minute

        if weekday >= 5:
            status, status_color = "CLOSED", C.RED
        elif 570 <= t < 960:
            status, status_color = "MARKET OPEN", C.GREEN
        elif 240 <= t < 570:
            status, status_color = "PRE-MARKET", C.YELLOW
        elif 960 <= t < 1200:
            status, status_color = "AFTER-HOURS", C.YELLOW
        else:
            status, status_color = "CLOSED", C.RED

        content.append("")
        content.append(f" {C.WHITE}{C.BOLD}{time_str}{C.RESET} {C.GRAY}ET{C.RESET}")
        content.append(f" {C.GRAY}{date_str}{C.RESET}")
        content.append("")
        content.append(f" {status_color}{C.BOLD}{status}{C.RESET}")
        content.append("")
        content.append(f" {C.DKGRAY}Refresh: {LP_REFRESH_INTERVAL}s{C.RESET}")
        content.append(f" {C.DKGRAY}Press key{C.RESET}")
        content.append(f" {C.DKGRAY}to exit{C.RESET}")
        return _make_panel("STATUS", content, pw, ph)

    # ── Panel: Top Movers ───────────────────────────────────────────────────

    def _panel_movers(data, pw, ph):
        content = []
        movers = data or {}
        gainers = movers.get("gainers", [])[:5]
        losers = movers.get("losers", [])[:5]

        content.append(f" {C.GREEN}{C.BOLD}▲ GAINERS{C.RESET}")
        for g in gainers:
            sym = g.get("symbol", "?")
            price = g.get("price", 0)
            pct = g.get("changePercent", g.get("pct_change", 0))
            content.append(f" {C.WHITE}{sym:<7}{C.RESET}{price:>8.2f} {C.GREEN}{pct:>+6.2f}%{C.RESET}")
        if not gainers:
            content.append(f" {C.DKGRAY}No data{C.RESET}")

        content.append(f" {C.RED}{C.BOLD}▼ LOSERS{C.RESET}")
        for l in losers:
            sym = l.get("symbol", "?")
            price = l.get("price", 0)
            pct = l.get("changePercent", l.get("pct_change", 0))
            content.append(f" {C.WHITE}{sym:<7}{C.RESET}{price:>8.2f} {C.RED}{pct:>+6.2f}%{C.RESET}")
        if not losers:
            content.append(f" {C.DKGRAY}No data{C.RESET}")

        return _make_panel("MOVERS", content, pw, ph)

    # ── Panel: Mini Chart ───────────────────────────────────────────────────

    def _panel_chart(data, pw, ph):
        chart_data = data or []
        if chart_data and ph >= 5:
            data_points = [(d.get("date", ""), d.get("close", 0)) for d in chart_data]
            values = [v for _, v in data_points if v]
            color = C.GREEN
            if len(values) >= 2:
                color = C.GREEN if values[-1] >= values[0] else C.RED
            # render_ascii_chart needs height>=7 for full chart; give it enough
            chart_h = max(7, ph - 2)
            chart_lines = render_ascii_chart(
                data_points, width=pw - 4, height=chart_h,
                title="", color=color
            )
            # Trim to fit panel (may clip summary/x-labels in tiny terminals)
            return _make_panel(f"CHART {LP_DEFAULT_CHART_TICKER}", chart_lines[:ph - 2], pw, ph)
        elif chart_data:
            # Too small for chart, show sparkline instead
            values = [d.get("close", 0) for d in chart_data if d.get("close")]
            if values:
                spark = sparkline(values, width=pw - 8)
                chg = values[-1] - values[0]
                color = C.GREEN if chg >= 0 else C.RED
                content = [
                    f" {C.WHITE}{LP_DEFAULT_CHART_TICKER} 1M{C.RESET}",
                    f" {color}{spark}{C.RESET}",
                    f" {C.WHITE}{values[-1]:.2f}{C.RESET} {color}{chg:+.2f}{C.RESET}",
                ]
            else:
                content = [f" {C.DKGRAY}No chart data{C.RESET}"]
            return _make_panel(f"CHART {LP_DEFAULT_CHART_TICKER}", content, pw, ph)
        else:
            return _make_panel(f"CHART {LP_DEFAULT_CHART_TICKER}",
                             [f" {C.DKGRAY}No chart data{C.RESET}"], pw, ph)

    # ── Panel: Watchlist ────────────────────────────────────────────────────

    def _panel_watchlist(data, pw, ph):
        content = []
        watchlist = data or []
        if watchlist:
            for item in watchlist[:ph - 3]:
                sym = item.get("symbol", "?")
                price = item.get("price", 0)
                pct = item.get("changePercent", 0) or 0
                chg_color = C.GREEN if pct >= 0 else C.RED
                content.append(f" {C.AMBER}{sym:<7}{C.WHITE}{price:>9.2f} {chg_color}{pct:>+6.2f}%{C.RESET}")
        else:
            content.append(f" {C.DKGRAY}Watchlist empty{C.RESET}")
            content.append(f" {C.DKGRAY}PORT ADD <SYM>{C.RESET}")
        return _make_panel("WATCHLIST", content, pw, ph)

    # ── Panel: News Headlines ───────────────────────────────────────────────

    def _panel_news(data, pw, ph):
        content = []
        inner = pw - 4
        news = data if isinstance(data, list) else None

        if news:
            for item in news[:ph - 3]:
                headline = item.get("headline", "")[:inner - 2]
                source = item.get("source", "")
                ts = item.get("datetime", "")
                if isinstance(ts, (int, float)):
                    ts = datetime.fromtimestamp(ts).strftime("%H:%M")
                elif isinstance(ts, str) and len(ts) > 10:
                    ts = ts[11:16]
                content.append(f" {C.WHITE}{headline}{C.RESET}")
                content.append(f"   {C.DKGRAY}{source}  {ts}{C.RESET}")
        else:
            content.append(f" {C.DKGRAY}Set FINNHUB_API_KEY{C.RESET}")
            content.append(f" {C.DKGRAY}for live news{C.RESET}")
            content.append(f" {C.DKGRAY}finnhub.io (free){C.RESET}")
        return _make_panel("NEWS", content, pw, ph)

    # ── Compose layout ──────────────────────────────────────────────────────

    if w < 80 or h < 24:
        lines = [f"  {C.RED}Terminal too small for Launchpad. Need 80x24 minimum.{C.RESET}"]
        return render_page(lines, security="", page_name="LP", width=w)

    usable_h = h - 4  # top bar + bottom bar + status line + padding
    row1_h = max(8, usable_h // 3)
    row2_h = max(8, usable_h // 3)
    row3_h = max(8, usable_h - row1_h - row2_h)

    # Column widths
    col_a = w * 38 // 100
    col_b = w * 38 // 100
    col_c = w - col_a - col_b
    col_d = w * 46 // 100
    col_e = w - col_d
    col_f = w * 46 // 100
    col_g = w - col_f

    # Build panels
    p_indices = _panel_indices(results.get("indices"), col_a, row1_h)
    p_sectors = _panel_sectors(results.get("sectors"), col_b, row1_h)
    p_clock = _panel_clock(col_c, row1_h)
    p_movers = _panel_movers(results.get("movers"), col_d, row2_h)
    p_chart = _panel_chart(results.get("chart"), col_e, row2_h)
    p_watch = _panel_watchlist(results.get("watchlist"), col_f, row3_h)
    p_news = _panel_news(results.get("news"), col_g, row3_h)

    # Merge rows
    row1 = merge_panels_horizontal(p_indices, p_sectors, p_clock,
                                    widths=[col_a, col_b, col_c])
    row2 = merge_panels_horizontal(p_movers, p_chart,
                                    widths=[col_d, col_e])
    row3 = merge_panels_horizontal(p_watch, p_news,
                                    widths=[col_f, col_g])

    content_lines = row1 + row2 + row3

    now = datetime.now()
    content_lines.append(
        f" {C.DKGRAY}Last refresh: {now.strftime('%H:%M:%S')}  │  "
        f"Auto-refresh: {LP_REFRESH_INTERVAL}s  │  "
        f"Press any key to exit{C.RESET}"
    )

    return render_page(content_lines, security="", page_name="LP", width=w)
