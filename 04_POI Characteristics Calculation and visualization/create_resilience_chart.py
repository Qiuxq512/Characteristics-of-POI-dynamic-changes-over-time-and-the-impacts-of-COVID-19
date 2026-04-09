#! /usr/bin/python
from collections import defaultdict
import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import sys

types = ['No change', 'Similar', 'Analog', 'Vacant']

type_mapping = {
    'No change': 'Retention',
    'Similar': 'Same-Type Replacement',
    'Analog': 'Cross-Type Replacement',
    'Vacant': 'Disappearance'
}

cat_to_color = {
    "Accomm.": "tab:blue",
    "Sports&Rec": "tab:orange",
    "Personal&HH": "tab:green",
    "Government": "tab:red",
    "Shopping": "tab:purple",
    "Scenic": "tab:brown",
    "Corporate": "tab:pink",
    "Mixed-Use": "tab:gray",
    "Catering": "tab:olive",
    "Finance": "tab:cyan",
    "Education": "magenta",
    "Medical": "gold",
}

category_translations = {
    "住宿服务": "Accommodations",
    "体育休闲服务": "Sports & Recreational",
    "金融保险服务": "Financial & Insurance",
    "生活服务": "Personal & Household Services",
    "购物服务": "Shopping",
    "公司企业": "Corporate Offices",
    "餐饮服务": "Catering & Dining",
    "科教文化服务": "Education & Cultural",
    "医疗保健服务": "Medical & Healthcare",
    "政府机构及社会团体": "Government",
    "风景名胜": "Scenic Spots",
    "商务住宅": "Mixed-Use Residential",
}

def parse_file(filename):
    data = {}
    with(open(filename, 'r') as file):
        lines = file.readlines()
        category = ""
        for line in lines:
            if line.startswith("Category:"):
                raw_category = line.split(":")[1].strip()
                category = category_translations.get(raw_category, raw_category)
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

def calculate_points_from_d_values(d_values1, d_values2, d_values3):
    points = []
    for category in d_values1:
        x = d_values2[category] - d_values1[category]
        y = d_values2[category] - d_values3[category]
        points.append({'category': category, 'x': x, 'y': y})
    return points

def normalize_points(points):
    xs = [p['x'] for p in points]
    ys = [p['y'] for p in points]
    x_min, x_max = min(xs), max(xs)
    y_min, y_max = min(ys), max(ys)
    for p in points:
        if x_max - x_min > 0:
            p['x'] = (p['x'] - x_min) / (x_max - x_min) * 2.5
        else:
            p['x'] = 50  # if all x are the same, put them in the middle
        if y_max - y_min > 0:
            p['y'] = (p['y'] - y_min) / (y_max - y_min) * 2.5
        else:
            p['y'] = 50  # if all y are the same, put them in the middle
    return points

def which_quadrant(x, y, x_thr, y_thr):
    if x >= x_thr and y >= y_thr:
        return "UR"
    elif x < x_thr and y >= y_thr:
        return "UL"
    elif x < x_thr and y < y_thr:
        return "LL"
    else:  # x >= x_thr and y < y_thr
        return "LR"

def main():
    if len(sys.argv) < 2:
        print("Usage: python create_line_chart.py <data_file1> <data_file2> ...")
        sys.exit(1)
    # Load parsed data
    data_files = sys.argv[1:]
    datasets = []
    d_values = []
    for file in data_files:
        data = parse_file(file)
        data = change_to_percentages(data)
        datasets.append(data)
        d_values.append(calculate_d_values(data))

    points = calculate_points_from_d_values(d_values[0], d_values[1], d_values[2])
    points = normalize_points(points)
    xs = [p['x'] for p in points]
    ys = [p['y'] for p in points]

    x_med = 1.3
    y_med = 1.3

    quad_names = {
        "UR": "Vulnerable",
        "UL": "Adaptive",
        "LR": "Vulnerable",
        "LL": "Stable"
    }

    groups = defaultdict(list)
    for p in points:
        quad = which_quadrant(p['x'], p['y'], x_med, y_med)
        groups[quad].append(p)

    fig,ax = plt.subplots(figsize=(10,7))

    style = {
        "LL": dict(marker="o", color="#2ca02c"),  # green circles
        "UL": dict(marker="s", color="#f5a623"),  # orange squares
        "UR": dict(marker="^", color="#d62728"),  # red triangles
        "LR": dict(marker="D", color="#1f77b4"),  # blue diamonds
    }

    handles = []
    for q in ["UL", "UR", "LL", "LR"]:  # control legend order
        pts = groups.get(q, [])
        if not pts:
            continue
        xs = [p["x"] for p in pts]
        ys = [p["y"] for p in pts]
        h = ax.scatter(
            xs, ys, s=60,
            edgecolors="black", linewidths=0.6,
            label=quad_names[q],
            **style[q]
        )
        handles.append(h)
        # annotate
        for p in pts:
            if p["category"] in ["Medical & Healthcare", "Financial & Insurance"]:
                ax.annotate(p["category"], (p["x"], p["y"]),
                            xytext=(-130, 1), textcoords="offset points", fontsize=12)
            else:
                ax.annotate(p["category"], (p["x"], p["y"]),
                            xytext=(4, 3), textcoords="offset points", fontsize=12)

    # Reference lines (the actual split)
    ax.axvline(x_med, color="gray", linestyle="--", linewidth=1, alpha=0.9)
    ax.axhline(y_med, color="gray", linestyle="--", linewidth=1, alpha=0.9)

    ax.set_xlabel("Impact Sensitivity", fontsize=14)
    ax.set_ylabel("Recovery Ability", fontsize=14)
    ax.set_title("Resilience Assessment of POI Categories (2016-2025)", fontsize=16)

    ax.tick_params(axis='both', labelsize=13)

    ax.grid(True, linestyle='--', alpha=0.6)
    ax.legend(handles=handles, title="Resilience Type", title_fontsize=12, fontsize=12, loc='lower right')

    plt.tight_layout()
    plt.savefig("resilience_chart.png")

if __name__ == "__main__":
    main()
