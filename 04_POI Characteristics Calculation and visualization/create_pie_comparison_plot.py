#! /usr/bin/python
import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import sys

types = ['No change', 'Similar', 'Analog', 'Vacant']

type_mapping = {
    'No change': 'Retention',
    'Similar': 'Homogenous Substitution',
    'Analog': 'Heterogeneous Substitution',
    'Vacant': 'Disappearance'
}

type_to_color = {
    "No change": "tab:purple",
    "Similar": "tab:olive",
    "Analog": "tab:cyan",
    "Vacant": "tab:red",
}

category_translations = {
    "住宿服务": "Accommodations",
    "体育休闲服务": "Sports & Recreation",
    "金融保险服务": "Financial & Insurance",
    "生活服务": "Personal & Household Services",
    "购物服务": "Shopping",
    "公司企业": "Corporate Offices",
    "餐饮服务": "Catering & Dining",
    "科教文化服务": "Education & Culture",
    "医疗保健服务": "Medical & Healthcare",
    "政府机构及社会团体": "Government",
    "风景名胜": "Scenic Spots",
    "商务住宅": "Mixed-Use Residential",
}

ordered_categories = [
    "Accommodations",
    "Sports & Recreation",
    "Financial & Insurance",
    "Personal & Household Services",
    "Shopping",
    "Corporate Offices",
    "Catering & Dining",
    "Education & Culture",
    "Medical & Healthcare",
    "Government",
    "Scenic Spots",
    "Mixed-Use Residential",
]

def parse_file(filename):
    data = {}
    for type in types:
        data[type] = 0
    with(open(filename, 'r') as file):
        lines = file.readlines()
        for line in lines:
            if ":" in line:
                key, val = line.split(":")
                key = key.strip()
                if key in types:
                    data[key] += int(val.strip())
            elif line.startswith("Detailed Results:"):
                continue
    return data

def change_to_percentages(data):
    total = sum(data.values())
    if total > 0:
        for type in data:
            data[type] = (data[type] / total) * 100
    return data

def get_label_from_file_name(filename):
    # expecting filenames in the format of: "poi_relation_output_<year>_to_<year>.txt"
    parts = filename.split('.')[0].split('_')
    if len(parts) >= 2:
        return f"{parts[-3]}-{parts[-1]}"
    return filename

def main():
    if len(sys.argv) < 2:
        print("Usage: python create_combined_plot.py <data_file1> <data_file2> ...")
        sys.exit(1)
    # Load parsed data
    data_files = sys.argv[1:]
    datasets = {}
    labels = []
    for file in data_files:
        data = parse_file(file)
        label = get_label_from_file_name(file)
        data = change_to_percentages(data)
        datasets[label] = data
        labels.append(label)

    # create pie charts (one subplot per period). support any number; arrange up to 3 columns
    n = len(labels)
    cols = min(3, n)
    rows = (n + cols - 1) // cols
    figsize = (4.2 * cols, 4.2 * rows)
    fig, axes = plt.subplots(rows, cols, figsize=figsize)
    if rows * cols == 1:
        axes = [axes]
    else:
        axes = np.array(axes).reshape(-1)

    pie_labels = [type_mapping[t] for t in types]
    pie_colors = [type_to_color[t] for t in types]

    for ax, label in zip(axes, labels):
        vals = [datasets[label][t] for t in types]
        wedges, texts, autotexts = ax.pie(
            vals,
            # labels=pie_labels,
            colors=pie_colors,
            autopct="%1.1f%%",
            startangle=0,
            counterclock=False,
            pctdistance=1.2,
            labeldistance=1.05,
            textprops={"fontsize": 10},
        )
        ax.set_title(label, fontsize=14, y=1.05)
        ax.axis("equal")
        for t in texts:
            t.set_fontsize(10)
        for at in autotexts:
            at.set_fontsize(12)
            at.set_weight("bold")

    # hide any unused axes
    for ax in axes[len(labels):]:
        ax.set_visible(False)

    # shared legend placed to the right
    fig.legend(pie_labels, loc="center left", bbox_to_anchor=(1.02, 0.5), fontsize=12, title="Type", title_fontsize=13)
    fig.suptitle('POI Change Type Distribution by Period', fontsize=16)
    plt.tight_layout(rect=[0, 0.03, 0.86, 0.95])
    outname = 'pie_charts_over_periods.png'
    plt.savefig(outname, bbox_inches="tight")
    print(f"Saved {outname}")

if __name__ == "__main__":
    main()
