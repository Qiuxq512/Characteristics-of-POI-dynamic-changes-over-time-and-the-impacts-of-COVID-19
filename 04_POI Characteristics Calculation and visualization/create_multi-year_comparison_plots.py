#! /usr/bin/python
import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import sys

types = ['No change', 'Similar', 'Analog', 'Vacant']

type_mapping = {
    'No change': 'Retention',
    'Similar': 'Homogenous Replacement',
    'Analog': 'Heterogeneous Replacement',
    'Vacant': 'Disappearance'
}

label_to_color = {
    "2016-2019": "tab:blue",
    "2019-2022": "tab:orange",
    "2022-2025": "tab:green",
    "2016-2025": "tab:red",
}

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
    # add extra type for no change + similar
    for category in data:
        added = data[category]['No change'] + data[category]['Similar']
        data[category]['No change + Similar'] = added
        added2 = data[category]['Analog'] + data[category]['Vacant']
        data[category]['Analog + Vacant'] = added2
    return data

def get_label_from_file_name(filename):
    # expecting filenames in the format of: "poi_relation_output_<year>_to_<year>.txt"
    parts = filename.split('.')[0].split('_')
    if len(parts) >= 2:
        return f"{parts[-3]}-{parts[-1]}"
    return filename

def main():
    if len(sys.argv) != 3:
        print("Usage: python create_multi-year_comparison_plots.py <data_file1> <data_file2>")
        sys.exit(1)
    # Load parsed data
    file1 = sys.argv[1]
    file2 = sys.argv[2]

    data1 = parse_file(file1)
    data1 = change_to_percentages(data1)
    label1 = get_label_from_file_name(file1)
    color1 = label_to_color.get(label1, "tab:blue")

    data2 = parse_file(file2)
    data2 = change_to_percentages(data2)
    label2 = get_label_from_file_name(file2)
    color2 = label_to_color.get(label2, "tab:orange")

    # Assume all datasets have the same categories
    categories = list(data1.keys())

    x = np.arange(len(categories))
    width = 0.4  # Adjust bar width based on number of datasets

    for field in types:
        fig, ax = plt.subplots(figsize=(10, 8))
        values1 = [data1[cat][field] for cat in categories]
        values2 = [data2[cat][field] for cat in categories]

        ax.bar(x - width/2, values1, width, label=label1, color=color1)
        ax.bar(x + width/2, values2, width, label=label2, color=color2)

        display_field = type_mapping[field]

        ax.set_xlabel('Category', fontsize=16)
        ax.set_ylabel(f'{display_field} Rate', fontsize=16)
        ax.set_title(f'{display_field} Comparison by Category Across Periods', fontsize=18)
        ax.set_xticks(x)
        ax.set_xticklabels(categories, rotation=45, ha='right', fontsize=12)
        ax.set_ylim(0, 80)
        ax.set_yticks(np.arange(0, 81, 10))
        ax.tick_params(axis='y', labelsize=12)
        ax.grid(axis='y', linestyle='--', alpha=0.5, linewidth=0.8)
        ax.set_axisbelow(True)
        ax.legend(fontsize=14)
        plt.tight_layout()
        plt.savefig(f'output_graphs/comparison_{display_field.replace(" ", "_")}.png')
        plt.close()

if __name__ == "__main__":
    main()
