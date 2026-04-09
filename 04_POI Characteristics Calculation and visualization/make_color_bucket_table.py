import numpy as np
from math import floor
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
from matplotlib.patches import Rectangle

import sys
# import matplotlib as mpl
# default font looks better
# mpl.rcParams["font.family"] = "Times New Roman"

types = ['No change', 'Similar', 'Analog', 'Vacant']

type_mapping = {
    'No change': 'Retention',
    'Similar': 'Same-Type',
    'Analog': 'Cross-Type',
    'Vacant': 'Disappear'
}

bins_by_col = {
    0: [0, 25, 50, 75, np.inf],
    1: [0, 10, 20, 40, np.inf],
    2: [0, 2.5, 5, 7.5, np.inf],
    3: [0, 5, 10, 15, np.inf]
}

def parse_file(filename):
    data = {}
    with(open(filename, 'r') as file):
        lines = file.readlines()
        category = ""
        for line in lines:
            if line.startswith("Category:"):
                category = line.split(":")[1].strip()
                data[category] = {}
            elif category:
                if ":" in line:
                    key, val = line.split(":")
                    key = key.strip()
                    if key in types:
                        data[category][key] = int(val.strip())
            elif line.startswith("Detailed Results:"):
                continue
    return data

def change_to_percentages(data):
    for category in data:
        total = 0
        for key in types:
            total += data[category].get(key, 0)
        if total > 0:
            for key in types:
                data[category][key] = (data[category].get(key, 0) / total) * 100
    return data


def mix_with_white(rgb, t):
    """
    t in [0,1]; t=0 -> white, t=1 -> pure color
    """
    r, g, b = rgb
    return (1 - (1 - r) * t, 1 - (1 - g) * t, 1 - (1 - b) * t)

def bucket_index_from_edges(v, edges):
    """
    Given sorted edges [e0, e1, ..., eN] (length N+1),
    return bucket idx in [0, N-1] such that v in [edges[i], edges[i+1]).
    The last bin is right-closed to include max.
    """
    # handle NaN: send to lightest bin (idx 0)
    if np.isnan(v):
        return 0
    # searchsorted places v into the interval; clamp to [0, N-1]
    idx = np.searchsorted(edges, v, side="right") - 1
    return max(0, min(idx, len(edges) - 2))

def color_for_value_by_column(v, col_idx, col_values, base_rgb, bins_by_col, n_levels=None):
    """
    v: cell value
    col_idx: which column this value belongs to
    col_values: whole column values (not used here, but you might want it)
    base_rgb: base color for this column
    bins_by_col: dict {col_idx: edges_list}; edges must be sorted, len>=2
    n_levels: if provided, override shade levels (useful to keep
              same #levels across columns even if edges count differs)
    """
    edges = bins_by_col.get(col_idx, None)
    if edges is None:
        raise ValueError(f"No bin edges provided for column {col_idx}")
    edges = np.array(edges, dtype=float)

    idx = bucket_index_from_edges(v, edges)
    # number of buckets for this column
    nb = (n_levels if n_levels is not None else len(edges) - 1)
    # map idx (0..nb-1) to shade strength (light -> dark)
    t = (idx + 1) / nb
    return mix_with_white(base_rgb, t)

def bucket_color(value, col_values, base_rgb, n_buckets=5, method="equal"):
    """
    Map value -> shaded color for a column.
      method: "equal" (equal-width bins) or "quantile"
    """
    v = float(value)
    vmin, vmax = np.min(col_values), np.max(col_values)
    if vmax == vmin:
        edges = np.linspace(vmin - 0.5, vmax + 0.5, n_buckets + 1)
    else:
        edges = np.linspace(vmin, vmax, n_buckets + 1)

    # find bucket index in [0, n_buckets-1]
    # rightmost closed so max value lands in the last bin
    idx = np.searchsorted(edges, v, side="right") - 1
    idx = max(0, min(idx, len(edges) - 2))  # clamp

    # shade strength increases with bucket index
    t = (idx + 1) / n_buckets  # 1/n, 2/n, ..., 1
    return mix_with_white(base_rgb, t)

# relying on the ordering in types
# TODO: use an actual ENUM so this isn't as brittle
def calculate_d_values(data):
    ret = {}
    for category in data:
        nc = data[category][types[0]]
        s = data[category][types[1]]
        a = data[category][types[2]]
        v = data[category][types[3]]
        d = (0.5 * (100 - nc)) + (0.1 * s) + (0.25 * a) + (0.15 * v)
        ret[category] = d
    return ret

# return a list of categories ranked by their D value
# d = .5 * nc + .1 * s + .25 * a + .15 * v
# D = .65 * 2019 d + .35 * 2022 d
def sorted_categories(data1, data2):
    d2019 = calculate_d_values(data1)
    d2022 = calculate_d_values(data2)
    final_d = {}
    for category in data1:
        final_d[category] = (0.65 * d2019[category]) + (0.35 * d2022[category])

    # now we finally have the D values to sort this data array by
    return sorted(final_d, key=lambda k: final_d[k], reverse=True)

# return an np.array of percentages
def sorted_data_array(sorted_categories, data1, data2):
    data_array = []
    for category in sorted_categories:
        row = []
        for key in types:
            row.append(data1[category][key])
            row.append(data2[category][key])
        data_array.append(row)
    return np.array(data_array, dtype=float)

def add_group_header(fig, ax, table, start_col, end_col, label,
                     pad_h_frac=0.001, box_h_frac=0.05, lw=2.0):
    """
    Draw a header spanning columns [start_col, end_col] above the 'I/R' header row.
      - pad_h_frac: vertical gap above the header row (in axes fraction)
      - box_h_frac: height of the header box (in axes fraction)
    """
    # Make sure positions are up-to-date
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    inv = ax.transAxes.inverted()

    # Top-left of start_col header cell
    b0 = table[(0, start_col)].get_window_extent(renderer=renderer)
    # Top-right of end_col header cell
    b1 = table[(0, end_col)].get_window_extent(renderer=renderer)

    # Convert from display (pixels) to axes coords
    (x0, y_top) = inv.transform((b0.x0, b0.y1))
    (x1, _)     = inv.transform((b1.x1, b1.y1))

    width = x1 - x0
    y_box = y_top + pad_h_frac
    box_h = box_h_frac

    patch = Rectangle((x0, y_box), width, box_h,
                           fill=False, lw=lw, transform=ax.transAxes, clip_on=False)

    ax.add_patch(patch)
    ax.text(x0 + width/2, y_box + box_h/2, label,
            ha="center", va="center", weight="bold", transform=ax.transAxes)
    return patch

def add_corner_cell_aligned_to_spanner(fig, ax, table, label, spanner_patch,
                                       lw=2.0, fontsize=12, facecolor="white"):
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    inv = ax.transAxes.inverted()

    # Row-label column width (far-left of table)
    b_rowlab = table[(1, -1)].get_window_extent(renderer=renderer)
    x0, _ = inv.transform((b_rowlab.x0, b_rowlab.y0))
    x1, _ = inv.transform((b_rowlab.x1, b_rowlab.y0))
    width = x1 - x0

    # Use EXACT same vertical band as the spanner we just drew
    offset = - 0.005 # change this if the cell's height is too big or small
    y = spanner_patch.get_y() - offset
    h = spanner_patch.get_height()

    rect = Rectangle((x0, y - h), width, 2 * h + offset,
                     linewidth=lw, edgecolor="black",
                     facecolor=facecolor, transform=ax.transAxes,
                     clip_on=False, zorder=5)
    ax.add_patch(rect)
    ax.text(x0 + width/2, y + offset, label,
            ha="center", va="center", fontsize=fontsize, weight="bold",
            transform=ax.transAxes, zorder=6)

def _range_label(lo, hi):
    if hi == np.inf: return f">{lo}%"
    if lo == 0: return f"<{hi}%"
    return f"{lo}–{hi}%"

def add_grouped_legend_2x2(fig, anchor_ax, bins_by_group, base_colors_by_group,
                           group_titles=("Retention","Same-Type","Cross-Type","Disappear"),
                           pad_right=0.02,              # gap to the right of the table (in figure fraction)
                           panel_width=0.30,            # total legend panel width (figure fraction)
                           col_gap=0.06, row_gap=0.08,  # gaps inside the panel (axes fraction)
                           title_fs=11, item_fs=10):
    """
    Draw a 2×2 grouped legend panel to the RIGHT of anchor_ax.
      bins_by_group: dict {0:[edges...], 1:[...], 2:[...], 3:[...]}
      base_colors_by_group: dict {0: "#hex", 1:..., 2:..., 3:...}
    """
    # --- place a container axes to the right of the table, vertically centered
    tb = anchor_ax.get_position()                # in figure coords
    x = tb.x1 + pad_right                        # left of legend panel
    y = tb.y0 + 0.15
    w = panel_width
    h = tb.height - 0.3
    panel = fig.add_axes([x, y, w, h])
    panel.set_axis_off()

    # layout: 2 columns × 2 rows in the panel (normalized coords)
    ncols, nrows = 2, 2
    cell_w = (1 - col_gap) / ncols
    cell_h = (1 - row_gap) / nrows

    def cell_rect(r, c):
        # r=0 top row, c=0 left col
        left = c * (cell_w + col_gap/ (ncols-1 if ncols>1 else 1))
        top  = 1 - (r+1)*cell_h - r*row_gap
        return left, top, cell_w, cell_h

    # draw each group panel
    for g in range(4):
        r, c = divmod(g, 2)  # 0:(0,0) 1:(0,1) 2:(1,0) 3:(1,1)
        left, top, cw, ch = cell_rect(r, c)

        # small margins inside the cell
        x0, y0 = left + 0.02*cw, top + 0.06*ch
        x1 = left + cw
        y = top + ch - 0.22*ch  # title line

        # title
        panel.text((left+left+cw)/2, top+ch-0.10*ch, group_titles[g],
                   ha="center", va="center", weight="bold", fontsize=title_fs, transform=panel.transAxes)

        # items
        edges = np.asarray(bins_by_group[g], dtype=float)
        nb = len(edges) - 1
        base = to_rgb(base_colors_by_group[g])

        # vertical space available below the title
        usable_h = 0.70 * ch   # fraction of the cell reserved for items
        line_h = usable_h / nb  # equal spacing for nb items
        y_start = top + ch - 0.30*ch  # start a bit below the title

        for i in range(nb):
            lo, hi = edges[i], edges[i+1]
            label = _range_label(lo, hi)
            shade = (i+1)/nb
            color = mix_with_white(base, shade)

            # box geometry
            bx = left + 0.04*cw
            by = y_start - i*line_h
            bw = 0.20*cw
            bh = 0.7*line_h   # make the box fill most of the line
            rect = Rectangle((bx, by), bw, bh, transform=panel.transAxes,
                            facecolor=color, edgecolor="none")
            panel.add_patch(rect)

            # text
            panel.text(bx + bw + 0.03*cw, by + bh/2, label,
                    ha="left", va="center", fontsize=item_fs, transform=panel.transAxes)

    # ensure the panel doesn’t get clipped if you save with tight bbox
    fig.canvas.draw_idle()

def output_d_values(data1, data2):
    d2019 = calculate_d_values(data1)
    d2022 = calculate_d_values(data2)
    final_d = {}
    for category in data1:
        final_d[category] = (0.65 * d2019[category]) + (0.35 * d2022[category])
    print("Category, 2019 D, 2022 D, Final D")
    for category in sorted(final_d, key=lambda k: final_d[k], reverse=True):
        print(f"{category}, {d2019[category]:.2f}, {d2022[category]:.2f}, {final_d[category]:.2f}")
    return

def main():
    if len(sys.argv) != 3:
        print("Usage: python make_color_bucket_table.py <data_file1> <data_file2>")
        sys.exit(1)
    # Load parsed data
    data1 = parse_file(sys.argv[1])
    data2 = parse_file(sys.argv[2])

    data1 = change_to_percentages(data1)
    data2 = change_to_percentages(data2)

    # Get shared categories and fields
    rows = sorted_categories(data1, data2)
    output_d_values(data1, data2)
    columns = [year for s in types for year in ("D", "R")]
    group_titles = [type_mapping[t] for t in types]
    data = sorted_data_array(rows, data1, data2)

    # One base color per column (any matplotlib color spec works: names, hex, RGB tuples)
    b_colors = ["#e74c3c", "#27ae60", "#2980b9", "#8e44ad"]  # red, green, blue, purple
    base_colors = [color for color in b_colors for year in (2019, 2022)]
    n_buckets = 4
    binning_method = "equal"   # or "quantile"

    fig, ax = plt.subplots(figsize=(9, 6))
    ax.axis("off")

    tbl = plt.table(
        cellText=data.astype(int),   # show ints for neatness; remove if you want floats
        rowLabels=rows,
        colLabels=columns,
        cellLoc="center",
        loc="center"
    )

    # Apply colors
    for (r, c), cell in tbl.get_celld().items():
        # skip header row (r == 0) and row-label column (c == -1)
        if r == 0 or c == -1:
            continue

        val = data[r - 1, c]  # table body starts at r=1
        base_rgb = to_rgb(base_colors[c])
        c2 = c + 1 if c % 2 == 0 else c - 1
        col_vals = np.concatenate([data[:, c], data[:, c2]])
        col_idx = floor(c / 2)
        color = color_for_value_by_column(val, col_idx, col_vals, base_rgb, bins_by_col)
        cell.set_facecolor(color)
        cell.get_text().set_text("")

    # optional: nicer fonts & layout
    for key, cell in tbl.get_celld().items():
        cell.set_edgecolor("0.8")

    tbl.scale(0.55,1.2)
    first_header = None
    # Add one label per pair: (0–1), (2–3), (4–5), (6–7)
    for g, title in enumerate(group_titles):
        if g == 0:
            first_header = add_group_header(fig, ax, tbl, 2*g, 2*g+1, title, lw=1.0)
        else:
            add_group_header(fig, ax, tbl, 2*g, 2*g+1, title, lw=1.0)

    # add_big_corner_cell(fig, ax, tbl, "POI Types")

    col_labels = list(type_mapping.values())
    plt.subplots_adjust(right=0.87)
    # plt.tight_layout()
    # Suppose you already defined bins_by_col and base_colors    
    add_corner_cell_aligned_to_spanner(fig, ax, tbl, "POI Types", first_header, lw=1.0, fontsize=12)

    add_grouped_legend_2x2(fig, ax, bins_by_col, {0: b_colors[0], 1: b_colors[1], 2: b_colors[2], 3: b_colors[3]},
                           group_titles=group_titles, pad_right=-0.16, panel_width=0.30,
                           col_gap=0.01, row_gap=0.01, title_fs=11, item_fs=10)

    plt.show()
    # plt.savefig("bucketed_comparison.png")

if __name__ == "__main__":
    main()
