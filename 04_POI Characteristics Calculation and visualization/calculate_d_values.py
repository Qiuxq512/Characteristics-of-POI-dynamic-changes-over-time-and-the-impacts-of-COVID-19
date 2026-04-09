import csv

types = ['No change', 'Similar', 'Analog', 'Vacant']

type_mapping = {
    'No change': 'Retention',
    'Similar': 'Same-Type',
    'Analog': 'Cross-Type',
    'Vacant': 'Disappear'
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
    import sys
    if len(sys.argv) < 2:
        print("Usage: python calculate_d_values.py <input_file>")
        return
    input_files = sys.argv[1:]
    d_values = {}
    print("Parsing data and calculating D values...")
    for input_file in input_files:
        data = parse_file(input_file)
        label = get_label_from_file_name(input_file)
        data = change_to_percentages(data)
        d_values[label] = calculate_d_values(data)
    # Write to CSV
    print("Writing D values to d_values_comparison.csv...")
    with open('d_values_comparison.csv', 'w', newline='') as csvfile:
        fieldnames = ['Category'] + list(d_values.keys())
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        categories = d_values[next(iter(d_values))].keys()
        for category in categories:
            row = {'Category': category}
            for label in d_values:
                row[label] = d_values[label][category]
            writer.writerow(row)
    print("Done.")

if __name__ == "__main__":
    main()