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
    if len(sys.argv) < 2:
        print("Usage: python create_comparison_plots.py <data_file1> <data_file2> ...")
        sys.exit(1)
    # Load parsed data
    data_files = sys.argv[1:]
    datasets = []
    labels = []
    for file in data_files:
        data = parse_file(file)
        label = get_label_from_file_name(file)
        data = change_to_percentages(data)
        datasets.append(data)
        labels.append(label)

    # Assume all datasets have the same categories
    categories = list(datasets[0].keys())

    x = np.arange(len(categories))
    width = 0.8 / len(datasets)  # Adjust bar width based on number of datasets

    for i, data in enumerate(datasets):
        label = labels[i]
        color = label_to_color.get(label, None)
        for field in types:
            fig, ax = plt.subplots(figsize=(9, 8))
            values = [data[cat][field] for cat in categories]
            ax.bar(x - 0.3 + width + width/2, values, width * 2, label=label, color=color)
            display_field = type_mapping[field]

            ax.set_xlabel('Category', fontsize=16)
            ax.set_ylabel(f'{display_field} Rate', fontsize=16)
            ax.set_title(f'{display_field} comparison by category', fontsize=18)
            ax.set_xticks(x)
            ax.set_xticklabels(categories, rotation=55, ha='right', fontsize=14)
            ax.set_ylim(0, 85)
            ax.set_yticks(np.arange(0, 86, 10))
            # ax.legend()

            plt.tight_layout()
            plt.savefig(f"output_graphs/poi_comparison_{display_field}_{label}.png")

if __name__ == "__main__":
    main()
