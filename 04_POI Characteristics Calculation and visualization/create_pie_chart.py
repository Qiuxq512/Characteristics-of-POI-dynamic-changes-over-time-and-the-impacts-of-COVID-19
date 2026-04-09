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

def get_total_types(data):
    totals = {key: 0 for key in types}
    for category in data:
        for key in types:
            totals[key] += data[category].get(key, 0)
    return totals

def get_label_from_file_name(filename):
    # expecting filenames in the format of: "poi_relation_output_<year>_to_<year>.txt"
    parts = filename.split('.')[0].split('_')
    if len(parts) >= 2:
        return f"{parts[-3]}-{parts[-1]}"
    return filename

def main():
    if len(sys.argv) < 3:
        print("Usage: python create_pie_chart.py <data_file1> <data_file2>")
        sys.exit(1)
    # Load parsed data
    file = sys.argv[1]
    data = parse_file(file)
    totals = get_total_types(data)

    file2 = sys.argv[2]
    data2 = parse_file(file2)
    totals2 = get_total_types(data2)

    # prepare labels/colors/values
    labels = [type_mapping[t] for t in types]
    colors = [type_to_color[t] for t in types]
    vals1 = [totals.get(t, 0) for t in types]
    vals2 = [totals2.get(t, 0) for t in types]

    fig, axes = plt.subplots(1, 2, figsize=(12, 5.5))
    for ax, vals, title in zip(
        axes,
        (vals1, vals2),
        (get_label_from_file_name(file), get_label_from_file_name(file2))
    ):
        wedges, texts, autotexts = ax.pie(
            vals,
            colors=colors,
            autopct="%1.1f%%",
            startangle=105,
            counterclock=False,
            textprops={"fontsize": 14},
        )
        ax.set_title(title, fontsize=18, y=0.97)
        ax.axis("equal")
        for t in texts + autotexts:
            t.set_fontsize(16)
            #t.set_weight('bold')

        for ax in axes:
            pos = ax.get_position()
            new_y0 = pos.y0 + 0.02
            ax.set_position([pos.x0, new_y0, pos.width, pos.height])

    fig.legend(labels, loc="center right", bbox_to_anchor=(1.0, 0.5), fontsize=14)
    fig.suptitle(f'POI Change Type Distribution Comparison        ', fontsize=18)
    plt.tight_layout(rect=[0, 0.06, 0.72, 1])

    outname = f"pie_comparison_{get_label_from_file_name(file)}_vs_{get_label_from_file_name(file2)}.png"
    plt.savefig(outname)
    print(f"Saved {outname}")

if __name__ == "__main__":
    main()