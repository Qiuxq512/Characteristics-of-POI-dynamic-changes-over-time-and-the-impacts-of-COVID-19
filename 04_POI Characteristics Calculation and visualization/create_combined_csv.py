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

    output_data = {}

    for category in categories:
        output_data[category] = {}
        for t in types:
            output_type = type_mapping[t]
            output_data[category][output_type] = data.get(category, {}).get(t, 0)

    # Write to combined CSV
    import csv
    output_csv_file = f"combined_output_{get_label_from_file_name(file)}.csv"
    with open(output_csv_file, mode='w', newline='') as csv_file:
        fieldnames = ['Category'] + list(type_mapping.values())
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)

        writer.writeheader()
        for category in categories:
            row = {'Category': category}
            row.update(output_data[category])
            writer.writerow(row)

if __name__ == "__main__":
    main()
