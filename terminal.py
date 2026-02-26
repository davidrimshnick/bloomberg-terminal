#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                                                                            ║
║   ██████╗ ██╗      ██████╗  ██████╗ ███╗   ███╗██████╗ ███████╗██████╗     ║
║   ██╔══██╗██║     ██╔═══██╗██╔═══██╗████╗ ████║██╔══██╗██╔════╝██╔══██╗   ║
║   ██████╔╝██║     ██║   ██║██║   ██║██╔████╔██║██████╔╝█████╗  ██████╔╝   ║
║   ██╔══██╗██║     ██║   ██║██║   ██║██║╚██╔╝██║██╔══██╗██╔══╝  ██╔══██╗   ║
║   ██████╔╝███████╗╚██████╔╝╚██████╔╝██║ ╚═╝ ██║██████╔╝███████╗██║  ██║   ║
║   ╚═════╝ ╚══════╝ ╚═════╝  ╚═════╝ ╚═╝     ╚═╝╚═════╝ ╚══════╝╚═╝  ╚═╝   ║
║                                                                            ║
║              Bloomberg Terminal Clone  •  Yahoo Finance + Finnhub          ║
║                                                                            ║
╚══════════════════════════════════════════════════════════════════════════════╝

Usage:
    python3 terminal.py              Launch interactive terminal
    python3 terminal.py AAPL QR      Quick: show Apple quote
    python3 terminal.py TOP          Quick: market overview

No API key required for basic features (yfinance).
Optional: export FINNHUB_API_KEY="your-key" for sentiment features.
"""

import os
import sys
import signal
import readline
from datetime import datetime

# Add current dir to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import Colors as C, Box as B, FUNCTION_CODES
from ui import (
    get_term_size, clear_screen, show_cursor, hide_cursor,
    render_top_bar, render_bottom_bar, draw_header_bar, pad
)
from screens import (
    screen_top, screen_quote, screen_graph, screen_financials,
    screen_description, screen_comps, screen_earnings, screen_movers,
    screen_sentiment, screen_ticker_sentiment, screen_portfolio,
    screen_holdings, screen_help, screen_analyst, screen_estimates,
    screen_launchpad
)


# ─── Globals ─────────────────────────────────────────────────────────────────
current_security = ""
command_history = []


def signal_handler(sig, frame):
    """Clean exit on Ctrl+C."""
    show_cursor()
    print(f"\n{C.AMBER}Terminal session ended.{C.RESET}")
    sys.exit(0)


signal.signal(signal.SIGINT, signal_handler)


# ─── Splash Screen ──────────────────────────────────────────────────────────

def show_splash():
    """Display Bloomberg-style splash screen."""
    w, h = get_term_size()
    clear_screen()

    splash = f"""
{C.AMBER}{C.BOLD}
    ╔══════════════════════════════════════════════════════════════════════╗
    ║                                                                    ║
    ║   ██████╗ ██╗      ██████╗  ██████╗ ███╗   ███╗██████╗ ██████╗    ║
    ║   ██╔══██╗██║     ██╔═══██╗██╔═══██╗████╗ ████║██╔══██╗██╔══██╗   ║
    ║   ██████╔╝██║     ██║   ██║██║   ██║██╔████╔██║██████╔╝██████╔╝   ║
    ║   ██╔══██╗██║     ██║   ██║██║   ██║██║╚██╔╝██║██╔══██╗██╔══██╗   ║
    ║   ██████╔╝███████╗╚██████╔╝╚██████╔╝██║ ╚═╝ ██║██████╔╝██║  ██║  ║
    ║   ╚═════╝ ╚══════╝ ╚═════╝  ╚═════╝ ╚═╝     ╚═╝╚═════╝ ╚═╝  ╚═╝ ║
    ║                                                                    ║
    ║{C.RESET}{C.AMBER}               OPEN SOURCE FINANCIAL DATA                  {C.BOLD}      ║
    ║                                                                    ║
    ╚══════════════════════════════════════════════════════════════════════╝{C.RESET}

    {C.ORANGE}Bloomberg Terminal Clone{C.RESET}  {C.GRAY}│{C.RESET}  {C.WHITE}Powered by Yahoo Finance (yfinance){C.RESET}
    {C.GRAY}────────────────────────────────────────────────────────────────{C.RESET}

    {C.YELLOW}Quick Start:{C.RESET}
    {C.DKGRAY}  ►{C.RESET} {C.CYAN}AAPL QR{C.RESET}    {C.GRAY}Real-time quote for Apple{C.RESET}
    {C.DKGRAY}  ►{C.RESET} {C.CYAN}TSLA GP{C.RESET}    {C.GRAY}Price chart for Tesla{C.RESET}
    {C.DKGRAY}  ►{C.RESET} {C.CYAN}LP{C.RESET}         {C.GRAY}Launchpad multi-panel dashboard{C.RESET}
    {C.DKGRAY}  ►{C.RESET} {C.CYAN}TOP{C.RESET}        {C.GRAY}Market overview dashboard{C.RESET}
    {C.DKGRAY}  ►{C.RESET} {C.CYAN}HELP{C.RESET}       {C.GRAY}Show all available functions{C.RESET}

    {C.DKGRAY}Type a command or press ENTER for market overview...{C.RESET}
"""
    print(splash)


# ─── Command Parser ──────────────────────────────────────────────────────────

def parse_command(raw_input):
    """
    Parse Bloomberg-style command input.

    Formats:
        AAPL QR          → security="AAPL", function="QR", args=[]
        AAPL GP 1Y       → security="AAPL", function="GP", args=["1Y"]
        TOP              → security=None, function="TOP", args=[]
        SENT             → security=None, function="SENT", args=[]
        PORT ADD AAPL    → security=None, function="PORT", args=["ADD", "AAPL"]
        HELP             → security=None, function="HELP", args=[]
    """
    global current_security

    parts = raw_input.strip().upper().split()
    if not parts:
        return None, "TOP", []

    # Check if first token is a known function (no ticker)
    no_ticker_funcs = {"TOP", "MOV", "SENT", "PORT", "HELP", "EXIT", "QUIT", "LP"}
    if parts[0] in no_ticker_funcs:
        return None, parts[0], parts[1:]

    # Check if first token is a function that needs a ticker
    ticker_funcs = {"QR", "GP", "FA", "DES", "COMP", "ANR", "ERN", "BSNT", "HLDS", "EST"}

    if len(parts) == 1:
        # Could be a ticker alone (default to QR) or a function
        if parts[0] in FUNCTION_CODES:
            if parts[0] in no_ticker_funcs:
                return None, parts[0], []
            elif current_security:
                return current_security, parts[0], []
            else:
                return None, parts[0], []
        else:
            # Assume it's a ticker, default to QR
            current_security = parts[0]
            return parts[0], "QR", []

    if len(parts) >= 2:
        if parts[1] in FUNCTION_CODES:
            current_security = parts[0]
            return parts[0], parts[1], parts[2:]
        elif parts[0] in ticker_funcs and current_security:
            return current_security, parts[0], parts[1:]
        else:
            # First is ticker, second might be function
            current_security = parts[0]
            if parts[1] in ticker_funcs or parts[1] in no_ticker_funcs:
                return parts[0], parts[1], parts[2:]
            else:
                return parts[0], "QR", parts[1:]

    return parts[0] if parts else None, "QR", []


# ─── Launchpad Auto-Refresh ─────────────────────────────────────────────────

def _run_launchpad(width, height):
    """Run the Launchpad dashboard with auto-refresh.

    Renders the dashboard, waits up to 30s for a keypress.
    If key pressed, exits. Otherwise refreshes.
    """
    import select
    import termios
    import tty
    from config import LP_REFRESH_INTERVAL

    # Non-TTY: single render only
    if not sys.stdin.isatty():
        clear_screen()
        output = screen_launchpad(width, height)
        sys.stdout.write(output)
        sys.stdout.flush()
        return

    old_settings = termios.tcgetattr(sys.stdin.fileno())

    try:
        hide_cursor()

        while True:
            # Render
            clear_screen()
            output = screen_launchpad(width, height)
            sys.stdout.write(output)
            sys.stdout.flush()

            # Wait for keypress or timeout
            tty.setraw(sys.stdin.fileno())
            ready, _, _ = select.select([sys.stdin], [], [], LP_REFRESH_INTERVAL)
            termios.tcsetattr(sys.stdin.fileno(), termios.TCSADRAIN, old_settings)

            if ready:
                sys.stdin.read(1)  # consume the keypress
                break
    except (KeyboardInterrupt, EOFError):
        pass
    finally:
        try:
            termios.tcsetattr(sys.stdin.fileno(), termios.TCSADRAIN, old_settings)
        except Exception:
            pass
        show_cursor()
        clear_screen()


# ─── Command Executor ────────────────────────────────────────────────────────

def execute_command(security, function, args):
    """Execute a Bloomberg function and display results."""
    w, h = get_term_size()

    try:
        if function == "EXIT" or function == "QUIT":
            show_cursor()
            print(f"\n{C.AMBER}Terminal session ended.{C.RESET}")
            sys.exit(0)

        elif function == "HELP":
            output = screen_help(w)

        elif function == "TOP":
            output = screen_top(w)

        elif function == "QR":
            if not security:
                print(f"  {C.RED}Error: QR requires a ticker symbol. Usage: AAPL QR{C.RESET}")
                return
            output = screen_quote(security, w)

        elif function == "GP":
            if not security:
                print(f"  {C.RED}Error: GP requires a ticker symbol. Usage: AAPL GP [period]{C.RESET}")
                return
            period = args[0] if args else "6M"
            output = screen_graph(security, w, period=period)

        elif function == "FA":
            if not security:
                print(f"  {C.RED}Error: FA requires a ticker symbol. Usage: AAPL FA{C.RESET}")
                return
            output = screen_financials(security, w)

        elif function == "DES":
            if not security:
                print(f"  {C.RED}Error: DES requires a ticker symbol. Usage: AAPL DES{C.RESET}")
                return
            output = screen_description(security, w)

        elif function == "COMP":
            if not security:
                print(f"  {C.RED}Error: COMP requires a ticker symbol. Usage: AAPL COMP{C.RESET}")
                return
            output = screen_comps(security, w)

        elif function == "ANR":
            if not security:
                print(f"  {C.RED}Error: ANR requires a ticker symbol. Usage: AAPL ANR{C.RESET}")
                return
            output = screen_analyst(security, w)

        elif function == "ERN":
            if not security:
                print(f"  {C.RED}Error: ERN requires a ticker symbol. Usage: AAPL ERN{C.RESET}")
                return
            output = screen_earnings(security, w)

        elif function == "EST":
            if not security:
                print(f"  {C.RED}Error: EST requires a ticker symbol. Usage: AAPL EST{C.RESET}")
                return
            output = screen_estimates(security, w)

        elif function == "MOV":
            output = screen_movers(w)

        elif function == "SENT":
            output = screen_sentiment(w)

        elif function == "BSNT":
            if not security:
                print(f"  {C.RED}Error: BSNT requires a ticker symbol. Usage: AAPL BSNT{C.RESET}")
                return
            output = screen_ticker_sentiment(security, w)

        elif function == "PORT":
            output = screen_portfolio(w, args=args)

        elif function == "HLDS":
            if not security:
                print(f"  {C.RED}Error: HLDS requires a ticker symbol. Usage: SPY HLDS{C.RESET}")
                return
            output = screen_holdings(security, w)

        elif function == "LP":
            _run_launchpad(w, h)
            return

        else:
            print(f"  {C.RED}Unknown function: {function}. Type HELP for available commands.{C.RESET}")
            return

        # Display the output
        clear_screen()
        print(output)

    except KeyboardInterrupt:
        pass
    except Exception as e:
        print(f"  {C.RED}Error: {str(e)}{C.RESET}")
        import traceback
        if os.environ.get("BB_DEBUG"):
            traceback.print_exc()


# ─── Command Prompt ──────────────────────────────────────────────────────────

def get_prompt():
    """Generate the Bloomberg-style command prompt."""
    now = datetime.now()
    time_str = now.strftime("%H:%M")
    sec_str = f" {current_security}" if current_security else ""
    return f"{C.BG_DARK}{C.AMBER}{sec_str} {C.YELLOW}{time_str}{C.WHITE} ▶ {C.RESET}"


# ─── Tab Completion ──────────────────────────────────────────────────────────

def completer(text, state):
    """Tab completion for function codes and common tickers."""
    options = list(FUNCTION_CODES.keys()) + [
        "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "TSLA", "META",
        "BRK-B", "JPM", "V", "UNH", "MA", "HD", "PG", "JNJ",
        "XOM", "BAC", "DIS", "NFLX", "INTC", "AMD", "CRM",
        "SPY", "QQQ", "IWM", "DIA", "VTI", "BTCUSD", "ETHUSD",
    ]
    matches = [o for o in options if o.startswith(text.upper())]
    if state < len(matches):
        return matches[state]
    return None


readline.set_completer(completer)
readline.parse_and_bind("tab: complete")
readline.set_completer_delims(' \t\n')


# ─── Main Loop ───────────────────────────────────────────────────────────────

def main():
    """Main entry point."""
    # Check that yfinance is installed
    try:
        import yfinance
    except ImportError:
        print(f"\n  {C.RED}{C.BOLD}yfinance not installed.{C.RESET}")
        print(f"  {C.GRAY}Run: pip install yfinance{C.RESET}\n")
        sys.exit(1)

    # Optional Finnhub key notice
    if not os.environ.get("FINNHUB_API_KEY"):
        pass  # Silently proceed - Finnhub tip shown in HELP and SENT screens

    # Check for command-line arguments (non-interactive mode)
    if len(sys.argv) > 1:
        raw_cmd = ' '.join(sys.argv[1:])
        security, function, args = parse_command(raw_cmd)
        execute_command(security, function, args)
        return

    # Interactive mode
    show_splash()

    while True:
        try:
            raw = input(get_prompt()).strip()
            if not raw:
                continue

            command_history.append(raw)
            security, function, args = parse_command(raw)
            execute_command(security, function, args)

        except KeyboardInterrupt:
            print()
            continue
        except EOFError:
            show_cursor()
            print(f"\n{C.AMBER}Terminal session ended.{C.RESET}")
            break


if __name__ == "__main__":
    main()
