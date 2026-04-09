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

label_to_color = {
    "2016-2019": "tab:blue",
    "2019-2022": "tab:orange",
    "2022-2025": "tab:green",
    "2016-2025": "tab:red",
}

category_translations = {
    "住宿服务": "Accommodations",
    "体育休闲服务": "Sports & Recreational",
    "购物服务": "Shopping",
    "金融保险服务": "Financial & Insurance",
    "生活服务": "Personal & Household Services",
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

# also reverses the key and category so we have:
# data['No change']['Accommodation'] = difference
def generate_difference_data(data1, data2):
    diff_data = {}
    for key in types:
        diff_data[key] = {}
    for category in data1:
        if category in data2:
            for key in types:
                val1 = data1[category].get(key, 0)
                val2 = data2[category].get(key, 0)
                diff_data[key][category] = val2 - val1
    return diff_data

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

def generate_d_value_difference(data1, data2):
    d1 = calculate_d_values(data1)
    d2 = calculate_d_values(data2)
    diff = {}
    for category in d1:
        if category in d2:
            diff[category] = d2[category] - d1[category]
    return diff

def convert_diff_to_z_scores(diff_data):
    for key in diff_data:
        values = list(diff_data[key].values())
        mean = np.mean(values)
        std = np.std(values)
        for category in diff_data[key]:
            if std > 0:
                z = (diff_data[key][category] - mean) / std
            else:
                z = 0
            diff_data[key][category] = z
    return diff_data

def convert_d_value_diff_to_z_scores(d_value_diff):
    values = list(d_value_diff.values())
    mean = np.mean(values)
    std = np.std(values)
    for category in d_value_diff:
        if std > 0:
            z = (d_value_diff[category] - mean) / std
        else:
            z = 0
        d_value_diff[category] = z
    return d_value_diff

def main():
    if len(sys.argv) < 2:
        print("Usage: python create_radar_chart.py <data_file1> <data_file2> ...")
        sys.exit(1)
    # Load parsed data
    data_files = sys.argv[1:]
    datasets = []
    for file in data_files:
        data = parse_file(file)
        data = change_to_percentages(data)
        datasets.append(data)

    if len(datasets) < 2:
        print("Need at least two data files to compare.")
        sys.exit(1)

    i = 1
    while i < len(datasets):
        data1 = datasets[i - 1]
        data2 = datasets[i]
        diff_data = generate_difference_data(data1, data2)
        diff_data = convert_diff_to_z_scores(diff_data)
        d_value_diff = generate_d_value_difference(data1, data2)
        d_value_diff = convert_d_value_diff_to_z_scores(d_value_diff)

        # generate a consistently ordered list of the categories
        labels = category_translations.values()

        angles = np.linspace(0, 2 * np.pi, len(labels), endpoint=False).tolist()
        angles += angles[:1]  # complete the loop

        fig, ax = plt.subplots(figsize=(14, 10), subplot_kw=dict(polar=True))

        for key in types:
            values = [diff_data[key][label] for label in labels]
            values += values[:1]  # complete the loop
            ax.plot(angles, values, label=type_mapping[key], linewidth=2)
            ax.fill(angles, values, alpha=0.15)

        # Add D value difference as a separate plot
        d_values = [d_value_diff[label] for label in labels]
        d_values += d_values[:1]
        ax.plot(angles, d_values, label='DCI', color='purple', linewidth=2)
        ax.fill(angles, d_values, color='purple', alpha=0.15)

        ax.set_xticks(angles[:-1])
        ax.set_xticklabels(labels, fontsize=16)
        ax.set_yticks([-2, -1, 0, 1, 2])
        ax.set_yticklabels([r"-2σ", r"-1σ", "0", r"+1σ", r"+2σ"], fontsize=16)
        ax.set_ylim(-2.5, 2.5)
        ax.set_title(f'Change Comparison using standard deviation (2016-2019 vs 2019-2022)', fontsize=18, y=1.1)
        ax.legend(loc='upper right', bbox_to_anchor=(1.25, 1.1), fontsize=14)

        for label in ax.get_yticklabels():
            label.set_zorder(10)

        plt.tight_layout()
        plt.savefig(f'radar_chart_comparison_{i}.png')

        i += 1


if __name__ == "__main__":
    main()
