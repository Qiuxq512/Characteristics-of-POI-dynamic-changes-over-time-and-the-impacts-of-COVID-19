#! /usr/bin/python
import re
import sys
import pandas as pd

type_mapping = {
    'No change': 'Retention',
    'Similar': 'Same-Type Replacement',
    'Analog': 'Cross-Type Replacement',
    'Vacant': 'Disappearance'
}

def extract_name_from_input(filename):
    match = re.search(r'output_(.+?)\.txt', filename)
    if match:
        return match.group(1)
    return "output"

def extract_data_from_poi_block(block_lines):
    # print(block_lines)
    name_line = block_lines[1].strip()
    id_line = block_lines[2].strip()
    category_line = block_lines[3].strip()
    latlng_line = block_lines[4].strip()

    name = name_line.split('=', 1)[1].rstrip(',')
    id = id_line.split('=', 1)[1].rstrip(',')
    category = category_line.split('=', 1)[1].rstrip(',')
    latlng = latlng_line.split('=', 1)[1].strip('()')
    lat, lng = latlng.split(',')
    return name, id, category, lat.strip(), lng.strip()


def main():
    data = []
    current_type = None
    input_file_name = sys.argv[1]

    lines = open(input_file_name, "r").readlines()
    i = 0
    while i < len(lines):
        line = lines[i].strip()
    # Detect type header
        header_match = re.match(r'^(?P<type>.+?) POIs:', line)
        if header_match:
            current_type = header_match.group('type')
            i += 1
            continue

    # Detect start of a POI block
        if line.startswith("POI("):
            block_lines = [line]
            i += 1
        # get 6 lines
            while i < len(lines) and "latlng" not in lines[i]:
                block_lines.append(lines[i].strip())
                i += 1
            if i < len(lines):
                block_lines.append(lines[i].strip())

            # format is such:
            # POI(
            #   name=<name>,
            #   id=<id>,
            #   category=<category>,
            #   latlng=(<lat>, <lng>)
            # ) in <year> is unchanged with POI(
            # so let's just do this manually
            name, id, category, lat, lng = extract_data_from_poi_block(block_lines)
            data.append({
                "name": name,
                "id": id,
                "category": category,
                "lat": lat,
                "lng": lng,
                "type": type_mapping.get(current_type, current_type)
            })
            # # Extract fields
            # m = re.search(
            #     r"name=(?P<name>[^,]+),\s*id=(?P<id>[^,]*),\s*category=(?P<category>[^,]+),\s*latlng=\((?P<lat>[^,]+),\s*(?P<lng>[^)]+)\)",
            #     block
            # )
            # if m:
            #     data.append({
            #     "name": m.group("name"),
            #     "id": m.group("id"),
            #     "category": m.group("category"),
            #     "lat": m.group("lat"),
            #     "lng": m.group("lng"),
            #     "type": type_mapping.get(current_type, current_type)
            # })



        i += 1

# Create DataFrame and display
    df = pd.DataFrame(data)

    csv_base_name = extract_name_from_input(input_file_name)

# for each unique category, write a separate CSV
    for category, subdf in df.groupby('category'):
    # sanitize category name for a filename
        safe_name = category.replace(" ", "_").replace("/", "-")
        filename = f"poi_{safe_name}_{csv_base_name}.csv"
        subdf.to_csv(
        filename,
        index=False,
        encoding="utf-8-sig"    # BOM so Excel picks up UTF-8
    )
        print(f"  • wrote {len(subdf)} rows to {filename!r}")

main()
