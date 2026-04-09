#! /usr/bin/python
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

ordered_categories = [
    "Catering & Dining",
    "Shopping",
    "Sports & Recreation",
    "Accommodations",
    "Personal & Household Services",
    "Corporate Offices",
    "Financial & Insurance",
    "Education & Culture",
    "Medical & Healthcare",
    "Scenic Spots",
    "Mixed-Use Residential",
    "Government",
]

# Approximate palette matched to the exported three-period line chart.
cat_to_color = {
    "Catering & Dining": "#1f77b4",
    "Government": "#ff7f0e",
    "Personal & Household Services": "#2ca02c",
    "Sports & Recreation": "#d62728",
    "Scenic Spots": "#9467bd",
    "Medical & Healthcare": "#8c564b",
    "Shopping": "#e377c2",
    "Accommodations": "#5f6368",
    "Corporate Offices": "#c06c00",
    "Education & Culture": "#008b8b",
    "Mixed-Use Residential": "#8a8f00",
    "Financial & Insurance": "#1d5f8c",
}

# cmap = plt.get_cmap('tab20')
# cat_to_color = {cat: matplotlib.colors.to_hex(cmap(i % 20)) for i, cat in enumerate(ordered_categories)}

category_translations = {
    "住宿服务": "Accommodations",
    "体育休闲服务": "Sports & Recreation",
    "生活服务": "Personal & Household Services",
    "政府机构及社会团体": "Government",
    "购物服务": "Shopping",
    "风景名胜": "Scenic Spots",
    "公司企业": "Corporate Offices",
    "商务住宅": "Mixed-Use Residential",
    "餐饮服务": "Catering & Dining",
    "金融保险服务": "Financial & Insurance",
    "科教文化服务": "Education & Culture",
    "医疗保健服务": "Medical & Healthcare",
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

def get_label_from_file_name(filename):
    # expecting filenames in the format of: "poi_relation_output_<year>_to_<year>.txt"
    parts = filename.split('.')[0].split('_')
    if len(parts) >= 2:
        return f"{parts[-3]}-{parts[-1]}"
    return filename

def main():
    if len(sys.argv) < 2:
        print("Usage: python create_line_chart.py <data_file1> <data_file2> ...")
        sys.exit(1)
    # Load parsed data
    data_files = sys.argv[1:]
    datasets = []
    labels = []
    for file in data_files:
        data = parse_file(file)
        data = change_to_percentages(data)
        datasets.append(data)
        labels.append(get_label_from_file_name(file))

    all_categories = ordered_categories

    category_d_values = {cat: [] for cat in all_categories}
    for data in datasets:
        d_values = calculate_d_values(data)
        for cat in all_categories:
            category_d_values[cat].append(d_values.get(cat, 0))

    x = np.arange(len(labels))
    plt.figure(figsize=(12, 7))
    for cat in all_categories:
        plt.plot(x, category_d_values[cat], marker='o', label=cat, color=cat_to_color.get(cat, None))

    plt.xlabel("Time Period", fontsize=14)
    plt.ylabel("DCI Value", fontsize=14)
    plt.title("DCI Value Changes Over Time", fontsize=16)
    plt.xticks(x, labels, fontsize=12)
    plt.legend(title="Category", title_fontsize=14, fontsize=12, bbox_to_anchor=(1.05, 1), loc='upper left')
    plt.grid()
    plt.tight_layout()
    plt.savefig("line_chart.png")


if __name__ == "__main__":
    main()
