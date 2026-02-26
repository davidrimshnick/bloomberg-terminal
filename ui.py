"""
Bloomberg Terminal UI Renderer
Handles all screen drawing, panels, tables, charts, and status bars.
"""
import os
import sys
import shutil
from datetime import datetime
from config import Colors as C, Box as B

def get_term_size():
    """Get terminal dimensions."""
    try:
        cols, rows = shutil.get_terminal_size()
        return max(cols, 80), max(rows, 24)
    except (ValueError, OSError):
        return 120, 40


def clear_screen():
    """Clear the terminal."""
    sys.stdout.write("\033[2J\033[H")
    sys.stdout.flush()


def move_cursor(row, col):
    """Move cursor to position (1-indexed)."""
    sys.stdout.write(f"\033[{row};{col}H")


def hide_cursor():
    sys.stdout.write("\033[?25l")
    sys.stdout.flush()


def show_cursor():
    sys.stdout.write("\033[?25h")
    sys.stdout.flush()


# ─── Text Helpers ────────────────────────────────────────────────────────────

def pad(text, width, align='left'):
    """Pad text to width, stripping ANSI codes for length calculation."""
    import re
    visible = re.sub(r'\033\[[0-9;]*m', '', text)
    diff = width - len(visible)
    if diff <= 0:
        return text
    if align == 'right':
        return ' ' * diff + text
    elif align == 'center':
        left = diff // 2
        right = diff - left
        return ' ' * left + text + ' ' * right
    return text + ' ' * diff


def truncate(text, width):
    """Truncate text to width, accounting for ANSI codes."""
    import re
    visible = re.sub(r'\033\[[0-9;]*m', '', text)
    if len(visible) <= width:
        return text
    # Need to truncate while preserving ANSI codes
    result = []
    vis_count = 0
    i = 0
    raw = str(text)
    while i < len(raw) and vis_count < width - 1:
        if raw[i] == '\033':
            # Consume entire ANSI sequence
            j = i + 1
            while j < len(raw) and raw[j] != 'm':
                j += 1
            result.append(raw[i:j+1])
            i = j + 1
        else:
            result.append(raw[i])
            vis_count += 1
            i += 1
    result.append('…')
    result.append(C.RESET)
    return ''.join(result)


def visible_len(text):
    """Return the visible length of a string, stripping ANSI codes."""
    import re
    return len(re.sub(r'\033\[[0-9;]*m', '', str(text)))


def merge_panels_horizontal(*panels, widths=None):
    """
    Merge multiple panels side-by-side, line by line.

    Each panel is a list of strings (lines). Returns a list of strings
    with panels composed horizontally, each padded to its target width.
    """
    if not panels:
        return []

    num_panels = len(panels)

    if widths is None:
        widths = []
        for panel in panels:
            max_vis = 0
            for line in panel:
                max_vis = max(max_vis, visible_len(line))
            widths.append(max_vis)

    max_height = max(len(p) for p in panels)

    result = []
    for row_idx in range(max_height):
        parts = []
        for p_idx, panel in enumerate(panels):
            w = widths[p_idx]
            if row_idx < len(panel):
                line = panel[row_idx]
                # Pad or truncate to exact width
                vl = visible_len(line)
                if vl < w:
                    parts.append(line + ' ' * (w - vl))
                else:
                    parts.append(line)
            else:
                parts.append(' ' * w)
        result.append(''.join(parts))

    return result


# ─── Panel & Box Drawing ────────────────────────────────────────────────────

def draw_box(width, height, title="", title_color=C.AMBER):
    """Draw a double-line box. Returns list of strings."""
    lines = []
    inner = width - 2

    # Top border with title
    if title:
        title_text = f" {title} "
        title_vis_len = len(title)  + 2
        remaining = inner - title_vis_len
        left_bar = remaining // 2
        right_bar = remaining - left_bar
        top = f"{C.AMBER}{B.TL}{B.H * left_bar}{C.RESET}{title_color}{C.BOLD}{title_text}{C.RESET}{C.AMBER}{B.H * right_bar}{B.TR}{C.RESET}"
    else:
        top = f"{C.AMBER}{B.TL}{B.H * inner}{B.TR}{C.RESET}"
    lines.append(top)

    # Empty interior lines
    for _ in range(height - 2):
        lines.append(f"{C.AMBER}{B.V}{C.RESET}{' ' * inner}{C.AMBER}{B.V}{C.RESET}")

    # Bottom border
    lines.append(f"{C.AMBER}{B.BL}{B.H * inner}{B.BR}{C.RESET}")
    return lines


def draw_single_sep(width):
    """Draw a single-line separator inside a double box."""
    inner = width - 2
    return f"{C.AMBER}{B.DsL}{C.DKAMBER}{B.h * inner}{C.AMBER}{B.DsR}{C.RESET}"


def draw_header_bar(text, width, bg=C.BG_AMBER, fg=C.WHITE):
    """Draw a solid colored header bar."""
    visible_text = pad(text, width)
    return f"{bg}{fg}{C.BOLD}{visible_text}{C.RESET}"


def draw_status_line(left_text, right_text, width, bg=C.BG_NAVY, fg=C.AMBER):
    """Draw a status bar with left and right aligned text."""
    import re
    left_vis = re.sub(r'\033\[[0-9;]*m', '', left_text)
    right_vis = re.sub(r'\033\[[0-9;]*m', '', right_text)
    gap = width - len(left_vis) - len(right_vis)
    if gap < 1:
        gap = 1
    return f"{bg}{fg}{left_text}{' ' * gap}{right_text}{C.RESET}"


# ─── Bloomberg Header & Footer ──────────────────────────────────────────────

def render_top_bar(width, security="", page_name=""):
    """Render the Bloomberg top navigation bar."""
    now = datetime.now()
    time_str = now.strftime("%H:%M:%S")
    date_str = now.strftime("%m/%d/%y")

    left = f" {C.BOLD}{C.ORANGE}BLOOMBERG{C.RESET}{C.BG_HEADER}{C.AMBER}  {security}"
    right = f"{page_name}  {C.WHITE}{date_str} {time_str} "
    return draw_status_line(left, right, width, bg=C.BG_HEADER, fg=C.AMBER)


def render_bottom_bar(width):
    """Render the Bloomberg bottom command bar."""
    cmds = [
        f"{C.YELLOW}1){C.AMBER}CORP",
        f"{C.YELLOW}2){C.AMBER}CMDTY",
        f"{C.YELLOW}3){C.AMBER}INDEX",
        f"{C.YELLOW}4){C.AMBER}CURR",
        f"{C.YELLOW}5){C.AMBER}M-MKT",
        f"{C.YELLOW}6){C.AMBER}GOVT",
        f"{C.YELLOW}7){C.AMBER}MTGE",
        f"{C.YELLOW}8){C.AMBER}MUNI",
        f"{C.YELLOW}9){C.AMBER}PFD",
        f"{C.YELLOW}0){C.AMBER}EQUITY",
    ]
    bar_text = "  ".join(cmds)
    return f"{C.BG_NAVY} {bar_text}{C.RESET}"


def render_command_line(width):
    """Render the Bloomberg command input line."""
    return f"{C.BG_DARK}{C.AMBER}{B.H * 2}{C.YELLOW}>{C.RESET}{C.BG_DARK}{C.WHITE} {C.RESET}"


# ─── Table Rendering ────────────────────────────────────────────────────────

def render_table(headers, rows, col_widths=None, width=None,
                 header_color=C.YELLOW, data_color=C.WHITE,
                 alt_color=C.GRAY, highlight_cols=None, align=None):
    """
    Render a Bloomberg-style table.

    headers: list of column header strings
    rows: list of lists (each inner list = one row)
    col_widths: list of ints for column widths (auto-calculated if None)
    highlight_cols: dict of {col_index: color_func} for conditional coloring
    align: list of 'left'/'right'/'center' per column
    """
    term_w = width or get_term_size()[0]
    num_cols = len(headers)

    if col_widths is None:
        # Auto-calculate
        col_widths = [len(h) + 2 for h in headers]
        for row in rows:
            for i, cell in enumerate(row):
                if i < num_cols:
                    import re
                    vis = re.sub(r'\033\[[0-9;]*m', '', str(cell))
                    col_widths[i] = max(col_widths[i], len(vis) + 2)
        # Cap total width
        total = sum(col_widths) + num_cols + 1
        if total > term_w - 4:
            scale = (term_w - 4 - num_cols - 1) / sum(col_widths)
            col_widths = [max(4, int(w * scale)) for w in col_widths]

    if align is None:
        align = ['left'] * num_cols

    lines = []

    # Header row
    header_cells = []
    for i, h in enumerate(headers):
        w = col_widths[i] if i < len(col_widths) else 10
        header_cells.append(f"{header_color}{C.BOLD}{pad(h, w, align[i])}{C.RESET}")
    sep = f"{C.DKGRAY}{B.v}{C.RESET}"
    lines.append(f" {sep}{sep.join(header_cells)}{sep}")

    # Separator
    sep_cells = []
    for w in col_widths:
        sep_cells.append(f"{C.DKGRAY}{B.h * w}{C.RESET}")
    lines.append(f" {C.DKGRAY}{B.lt}{(B.cr).join(sep_cells)}{B.rt}{C.RESET}")

    # Data rows
    for r_idx, row in enumerate(rows):
        row_color = data_color if r_idx % 2 == 0 else alt_color
        cells = []
        for i in range(num_cols):
            w = col_widths[i] if i < len(col_widths) else 10
            cell_val = str(row[i]) if i < len(row) else ""
            cell_text = truncate(cell_val, w)

            # Apply highlight function if specified
            if highlight_cols and i in highlight_cols:
                color = highlight_cols[i](cell_val)
                cells.append(f"{color}{pad(cell_text, w, align[i])}{C.RESET}")
            else:
                cells.append(f"{row_color}{pad(cell_text, w, align[i])}{C.RESET}")
        lines.append(f" {sep}{sep.join(cells)}{sep}")

    return lines


# ─── ASCII Chart ─────────────────────────────────────────────────────────────

def render_ascii_chart(data_points, width=80, height=20, title="",
                        y_label="", color=C.GREEN, show_volume=False,
                        volume_data=None):
    """
    Render a Bloomberg-style ASCII price chart.

    data_points: list of (label, value) tuples
    """
    if not data_points:
        return [f"{C.RED} No data available for chart.{C.RESET}"]

    values = [v for _, v in data_points if v is not None]
    if not values:
        return [f"{C.RED} No numeric data for chart.{C.RESET}"]

    labels = [l for l, _ in data_points]

    min_val = min(values)
    max_val = max(values)
    val_range = max_val - min_val
    if val_range == 0:
        val_range = 1

    chart_w = width - 12  # Leave room for Y axis labels
    chart_h = height - 4   # Leave room for title and X axis

    if chart_w < 10 or chart_h < 3:
        return [f"{C.RED} Terminal too small for chart.{C.RESET}"]

    lines = []

    # Title
    if title:
        lines.append(f"  {C.AMBER}{C.BOLD}{title}{C.RESET}")
        lines.append("")

    # Build chart grid
    grid = [[' ' for _ in range(chart_w)] for _ in range(chart_h)]

    # Plot data points
    step = max(1, len(values) / chart_w)
    plotted = []
    for x in range(chart_w):
        idx = int(x * step)
        if idx < len(values):
            y_norm = (values[idx] - min_val) / val_range
            y_pos = int(y_norm * (chart_h - 1))
            y_pos = chart_h - 1 - y_pos  # Flip Y axis
            plotted.append((x, y_pos, values[idx]))
            grid[y_pos][x] = '█'
            # Fill below the line with lighter chars for area chart effect
            for fill_y in range(y_pos + 1, chart_h):
                grid[fill_y][x] = '░'

    # Connect dots with lines
    for i in range(1, len(plotted)):
        x1, y1, _ = plotted[i-1]
        x2, y2, _ = plotted[i]
        if abs(y2 - y1) > 1:
            # Draw connecting line
            steps = abs(y2 - y1)
            for s in range(1, steps):
                iy = y1 + (y2 - y1) * s // steps
                ix = x1 + (x2 - x1) * s // steps
                if 0 <= iy < chart_h and 0 <= ix < chart_w:
                    if grid[iy][ix] == ' ':
                        grid[iy][ix] = '▌'

    # Render with Y axis labels
    for row in range(chart_h):
        # Y axis value
        y_val = max_val - (row / (chart_h - 1)) * val_range
        y_label_str = f"{y_val:>9.2f}"
        row_str = ''.join(grid[row])
        # Color the chart elements
        colored_row = ""
        for ch in row_str:
            if ch == '█':
                colored_row += f"{color}{ch}"
            elif ch == '░':
                colored_row += f"{C.DKGRAY}{ch}"
            elif ch == '▌':
                colored_row += f"{color}{ch}"
            else:
                colored_row += f"{C.DKGRAY}·"
        lines.append(f"{C.GRAY}{y_label_str}{C.DKGRAY}│{colored_row}{C.RESET}")

    # X axis
    x_axis = f"{' ' * 10}{C.DKGRAY}{'─' * chart_w}{C.RESET}"
    lines.append(x_axis)

    # X axis labels
    if labels:
        x_labels = ""
        label_positions = [0, len(labels)//4, len(labels)//2, 3*len(labels)//4, len(labels)-1]
        label_line = [' '] * chart_w
        for pos in label_positions:
            if pos < len(labels):
                lbl = labels[pos][:10]
                x_pos = int(pos * chart_w / max(len(labels), 1))
                for ci, ch in enumerate(lbl):
                    if x_pos + ci < chart_w:
                        label_line[x_pos + ci] = ch
        lines.append(f"{' ' * 10}{C.GRAY}{''.join(label_line)}{C.RESET}")

    # Summary line
    if values:
        first, last = values[0], values[-1]
        change = last - first
        pct = (change / first * 100) if first != 0 else 0
        chg_color = C.GREEN if change >= 0 else C.RED
        arrow = "▲" if change >= 0 else "▼"
        lines.append(f"  {C.WHITE}Last: {color}{last:.2f}  {chg_color}{arrow} {change:+.2f} ({pct:+.2f}%){C.RESET}  {C.GRAY}High: {max_val:.2f}  Low: {min_val:.2f}{C.RESET}")

    return lines


# ─── Sparkline ───────────────────────────────────────────────────────────────

def sparkline(values, width=20):
    """Generate a mini sparkline string."""
    if not values:
        return ""
    blocks = " ▁▂▃▄▅▆▇█"
    mn = min(values)
    mx = max(values)
    rng = mx - mn if mx != mn else 1

    # Resample to width
    step = max(1, len(values) / width)
    result = ""
    for i in range(width):
        idx = min(int(i * step), len(values) - 1)
        norm = (values[idx] - mn) / rng
        block_idx = int(norm * (len(blocks) - 1))
        result += blocks[block_idx]
    return result


# ─── Loading Indicator ──────────────────────────────────────────────────────

def show_loading(message="Loading", width=None):
    """Display a Bloomberg-style loading message."""
    w = width or get_term_size()[0]
    print(f"\r{C.BG_DARK}{C.YELLOW} ◆ {message}...{' ' * (w - len(message) - 6)}{C.RESET}", end='', flush=True)


def clear_loading(width=None):
    """Clear the loading line."""
    w = width or get_term_size()[0]
    print(f"\r{' ' * w}\r", end='', flush=True)


# ─── Page Frame ──────────────────────────────────────────────────────────────

def render_page(content_lines, security="", page_name="", width=None):
    """Render a full Bloomberg page with header and footer."""
    w = width or get_term_size()[0]
    output = []

    # Top bar
    output.append(render_top_bar(w, security=security, page_name=page_name))

    # Content
    for line in content_lines:
        output.append(line)

    # Bottom bar
    output.append(render_bottom_bar(w))

    return '\n'.join(output)
