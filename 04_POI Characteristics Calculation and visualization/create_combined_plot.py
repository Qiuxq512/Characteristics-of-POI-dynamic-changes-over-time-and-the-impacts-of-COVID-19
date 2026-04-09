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

def change_to_percentages(data):
    for category in data:
        total = 0
        for key in types:
            total += data[category].get(key, 0)
        if total > 0:
            for key in types:
                data[category][key] = (data[category].get(key, 0) / total) * 100
    return data

def get_label_from_file_name(filename):
    # expecting filenames in the format of: "poi_relation_output_<year>_to_<year>.txt"
    parts = filename.split('.')[0].split('_')
    if len(parts) >= 2:
        return f"{parts[-3]}-{parts[-1]}"
    return filename

def main():
    if len(sys.argv) < 2:
        print("Usage: python create_combined_plot.py <data_file>")
        sys.exit(1)
    # Load parsed data
    file = sys.argv[1]
    data = parse_file(file)
    data = change_to_percentages(data)

    # Assume all datasets have the same categories
    categories = ordered_categories

    x = np.arange(len(categories))
    width = 0.18

    fig, ax = plt.subplots(figsize=(12, 7))

    years = get_label_from_file_name(file)

    for i, t in enumerate(types):
        values = [data[cat][t] for cat in categories]
        ax.bar(x + i * width - (width * (len(types)-1)/2), values, width, label=type_mapping[t], color=type_to_color[t])

    ax.set_xlabel('Category', fontsize=16)
    ax.set_ylabel('Percentage (%)', fontsize=16)
    ax.set_ylim(top=90)
    ax.set_title(f'POI Change Type Distribution by Category ({years})', fontsize=18)
    ax.set_xticks(x)
    ax.set_xticklabels(categories, rotation=45, ha='right', fontsize=14)
    ax.legend(fontsize=14, loc='upper left')
    plt.tight_layout()
    plt.savefig(f'combined_bar_chart_{years}.png')

if __name__ == "__main__":
    main()
