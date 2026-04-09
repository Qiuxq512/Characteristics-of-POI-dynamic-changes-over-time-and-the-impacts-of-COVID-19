#! /usr/bin/python
from decimal import Decimal
import numpy as np
from sklearn.neighbors import KDTree
import pyproj
import sys
import json

DEFAULT_RADIUS = 20
EXPANDED_RADIUS = 100
FOLLOWUP_RADIUS = 10

class POI:
    def __init__(self, dict_data, category=''):
        self.name = dict_data.get('name', '')
        self.id = dict_data.get('id', '')
        self.category = dict_data.get('大类', '') or dict_data.get('bigType', '')
        # the data we're pulling from references coordinates in a lot of different ways
        self.latitude = round(float(dict_data.get('lat', '0.0')), 10)
        self.longitude = round(float(dict_data.get('lon', '0.0')), 10)
        if self.latitude == 0.0 and self.longitude == 0.0:
            self.latitude = round(float(dict_data.get('wgs84y', '0.0')), 10)
            self.longitude = round(float(dict_data.get('wgs84x', '0.0')), 10)
        if self.latitude == 0.0 and self.longitude == 0.0:
            self.latitude = round(float(dict_data.get('wgs84_y', '0.0')), 10)
            self.longitude = round(float(dict_data.get('wgs84_x', '0.0')), 10)
        if self.latitude == 0.0 and self.longitude == 0.0:
            self.latitude = round(float(dict_data.get('lat_wgs84', '0.0')), 10)
            self.longitude = round(float(dict_data.get('lon_wgs84', '0.0')), 10)
        self.latlng = (self.latitude, self.longitude)

    def __repr__(self):
        return f"""POI(
        name={self.name},
        id={self.id},
        category={self.category},
        latlng={self.latlng}
    )"""

    def isSame(self, other):
        """
        Check if this POI is the same as another POI based on name and category.
        """
        return self.name == other.name and self.category == other.category

    def isBlank(self):
        """
        Check if this POI is blank (i.e., has no name or category).
        """
        return not self.name and not self.category

class POICollection:
    def __init__(self, poi_list):
        self.poi_list = poi_list
        self.central_point = self._find_central_point()
        self.proj = self._get_utm_projection()
        self.tree = self._build_kd_tree()

    def _find_central_point(self):
        """
        Find the central point of the POI collection.
        This is a simple average of latitudes and longitudes.
        """
        valid_pois = [poi for poi in self.poi_list if poi.latitude != 0.0 and poi.longitude != 0.0]
        if not valid_pois:
            raise ValueError("No valid POIs with non-zero latitude and longitude found.")
        latitudes = [poi.latitude for poi in valid_pois]
        longitudes = [poi.longitude for poi in valid_pois]
        avg_lat = sum(latitudes) / len(latitudes)
        avg_lon = sum(longitudes) / len(longitudes)
        print(f"Central point calculated: ({avg_lat}, {avg_lon})")
        return (avg_lat, avg_lon)

    def _get_utm_projection(self):
        """
        Get the UTM projection for the central point of the POI collection.
        """
        utm_zone = int((self.central_point[1] + 180) // 6) + 1
        return pyproj.Proj(proj='utm', zone=utm_zone, ellps='WGS84')

    def _build_kd_tree(self):
        latitudes = [poi.latitude for poi in self.poi_list]
        longitudes = [poi.longitude for poi in self.poi_list]
        projected_xy = np.array([self.proj(lng,lat) for lat,lng in list(zip(latitudes, longitudes))])
        mask_bad = ~np.isfinite(projected_xy).all(axis=1)      # True for rows with Inf or NaN
        bad_idxs = np.nonzero(mask_bad)[0]
        if bad_idxs.size > 0:
            print(f"Warning: Found {len(bad_idxs)} POIs with invalid coordinates (Inf or NaN).")
            print("These POIs will be excluded from the KDTree.")
            for idx in bad_idxs:
                print(f"Invalid POI at index {idx}: {self.poi_list[idx]}")
        return KDTree(projected_xy, metric='euclidean')

    def query(self, point, radius=DEFAULT_RADIUS, show_distances=False):
        """
        Query the POI collection for points within a given radius of a specified point.
        Point must be in (lat,lng) order
        """
        # we reverse the order here because that's what the proj function expects
        px,py = self.proj(point[1], point[0])
        indices = self.tree.query_radius([[px,py]], r=radius, return_distance=show_distances)
        if show_distances:
            return [self.poi_list[i] for i in indices[0][0]], indices[1][0]
        return [self.poi_list[i] for i in indices[0]]

def parse_csv(csv_data, category=''):
    """
    Parse CSV data into a list of POI objects.

    Args:
        csv_data (str): The CSV data as a string.

    Returns:
        list: A list of POI objects.
    """
    import csv
    from io import StringIO

    poi_list = []
    csv_reader = csv.DictReader(StringIO(csv_data))
    for row in csv_reader:
        poi = POI(row, category=category) if category else POI(row)
        # don't add blank POIs
        if not poi.isBlank():
            poi_list.append(poi)

    return poi_list

def pois_by_category(poi_list):
    """
    Group POIs by their category.

    Args:
        poi_list (list): List of POI objects.

    Returns:
        dict: A dictionary with categories as keys and lists of POIs as values.
    """
    category_dict = {}
    for poi in poi_list:
        if poi.category not in category_dict:
            category_dict[poi.category] = []
        category_dict[poi.category].append(poi)
    return category_dict

def poi_collection_by_category(category_dict):
    """
    Create a POICollection for each category.

    Args:
        category_dict (dict): Dictionary with categories as keys and lists of POIs as values.

    Returns:
        dict: A dictionary with categories as keys and POICollection objects as values.
    """
    collection_dict = {}
    for category, pois in category_dict.items():
        print(f"Creating POICollection for category: {category} with {len(pois)} POIs")
        collection_dict[category] = POICollection(pois)
    return collection_dict

def find_nearest_poi(poi_collection, poi, radius, all_pois=False):
    """
    Find the nearest POI to the given POI within a specified radius.

    Args:
        poi_collection (POICollection): The collection of POIs to search in.
        poi (POI): The POI to find the nearest match for.
        radius (float): The search radius in meters.
        all_pois (bool): If True, return all POIs within the radius, otherwise return only the nearest one.

    Returns:
        POI: The nearest POI within the specified radius, or None if no POI is found.
    """
    pois, distances = poi_collection.query(poi.latlng, radius=radius, show_distances=True)
    sorted_pois = sorted(zip(pois, distances), key=lambda x: x[1])
    if all_pois:
        return sorted_pois
    return sorted_pois[0][0]

def add_results_to_category_hash(poi_pairs, category_hash, result_type):
    """
    Add results to the category hash for a specific result type.

    Args:
        poi_pairs (list): List of tuples containing POI pairs.
        category_hash (dict): The hash to store results categorized by POI type.
        result_type (str): The type of result ('no_change', 'similar', 'analog', 'vacant', 'multiple').
    """
    for poi, related in poi_pairs:
        category = poi.category
        if category not in category_hash:
            category_hash[category] = {'no_change': [], 'similar': [], 'analog': [], 'vacant': [], 'multiple': []}
        category_hash[category][result_type].append((poi, related))
    return category_hash

def count_categories_in_related(poi_pairs):
    """
    Count the number of POIs in each category from a list of POI pairs.

    Args:
        poi_pairs (list): List of tuples containing POI pairs.

    Returns:
        dict: A dictionary with categories as keys and counts as values.
    """
    category_count = {}
    for _, related in poi_pairs:
        category = related.category
        if category not in category_count:
            category_count[category] = 0
        category_count[category] += 1
    return category_count

def get_poi_list_from_file(csv_list, show_pois=False):
    with open(csv_list, 'r', encoding='utf-8') as f:
        name_list = f.read()

    poi_list = []

    print(f"Parsing CSV data from {csv_list}...")

    for line in name_list.splitlines():
        if not line.strip():
            continue
        csv_file = line.strip()
        print(f"Loading {csv_file}...")
        category = csv_file.split('_')[0]
        try:
            with open(csv_file, 'r', encoding='utf-8') as f:
                csv_data = f.read()
        except UnicodeDecodeError:
            with open(csv_file, 'r', encoding='gb18030') as f:
                csv_data = f.read()
        print(f"Parsing CSV data from {csv_file}...")
        poi_list.extend(parse_csv(csv_data, category=category))

    print(f"Parsed {len(poi_list)} POIs from {csv_list}.")
    if show_pois:
        print(f"Showing first 5 POIs:")
        for poi in poi_list[:5]:
            print(poi)
    return poi_list

def aggregate_results(category_results_hash):
    """
    Aggregate results from the category results hash into a summary.

    Args:
        category_results_hash (dict): The hash containing categorized results.

    Returns:
        dict: A summary of results with values as lists.
    """
    summary = {
        'no_change': [],
        'similar': [],
        'analog': [],
        'vacant': [],
        'multiple': []
    }

    for _, results in category_results_hash.items():
        summary['no_change'].extend(results['no_change'])
        summary['similar'].extend(results['similar'])
        summary['analog'].extend(results['analog'])
        summary['vacant'].extend(results['vacant'])
        summary['multiple'].extend(results['multiple'])

    return summary

def main():
    if len(sys.argv) != 5:
        if len(sys.argv) != 4:
            print("Usage: python find_related_poi.py <csv_list> <check_list> <config json> <radius in meters (optional)>")
            sys.exit(1)
        else:
            print("Assuming radius is 50 meters...")
            radius = 50
    else:
        radius = sys.argv[4]

    csv_list = sys.argv[1]
    check_names_list = sys.argv[2]
    poi_config_json_name = sys.argv[3]

    print(f"Loading POI data from {csv_list}...")
    poi_list = get_poi_list_from_file(csv_list)

    print(f"Loading check data from {check_names_list}...")
    check_list = get_poi_list_from_file(check_names_list)

    print(f"Parsed {len(poi_list)} POIs.")
    print(f"Parsed {len(check_list)} check POIs.")

    print(f"Parsing POI config json...")
    with open(poi_config_json_name, 'r', encoding='utf-8') as f:
        poi_config = json.load(f)

    expanded_range_category_list = []
    limited_range_category_list = []

    for key, val in poi_config.items():
        if val == 'expanded':
            expanded_range_category_list.append(key)
        if val == 'limited':
            limited_range_category_list.append(key)

    print(f"Expanded range categories: {expanded_range_category_list}")
    print(f"Limited range categories: {limited_range_category_list}")

    # print("Building POI collection...")
    # poi_collection = POICollection(poi_list)
    # print("POI collection built successfully.")

    no_change_pois = []
    similar_pois = []
    analog_pois = []
    vacant_pois = []
    multiple_pois = []
    anomalies = []

    # New logic
    # for each category
    # check to see if any of the same POI exist in the search area (based on configs)
    # then check to see if any similar POIs exist in the search area
    # if not, set aside these POIs for later
    # any found POIs are removed from the pool for future searches
    # once all categories have been processed, do another run for any leftover POIs
    # now we can match up POIs that might be analog
    # use a smaller circle for this, maybe 10-20m?
    # any that are not found are vacant

    # TODO:
    # when parsing the POI list, put them into category lists
    # make a KDTree per category
    # do the same/similar processing
    # make a KDTree for the leftover POIs
    # can we combine them into one KDTree? I think we can and should

    print("Creating POI collections by category...")
    category_dict = pois_by_category(poi_list)
    category_collections = poi_collection_by_category(category_dict)
    print("POI collections created successfully.")

    # Initialize results hash
    category_results_hash = {}
    for category in category_collections:
        category_results_hash[category] = {'no_change': [], 'similar': [], 'analog': [], 'vacant': [], 'multiple': []}

    followup_pois = []
    used_pois = set()

    print("Starting first pass for no change and similar POIs...")

    # First pass: check each POI in the check list against the category collections
    for poi in check_list:
        category = poi.category
        if category not in category_collections:
            print(f"Category '{category}' not found in category collections. Skipping POI: {poi}")
            continue
        poi_collection = category_collections[category]
        if category in expanded_range_category_list:
            used_radius = EXPANDED_RADIUS
        else:
            used_radius = radius
        related_pois = poi_collection.query(poi.latlng, radius=used_radius)
        if not related_pois:
            followup_pois.append(poi)
            continue
        same_pois = [r for r in related_pois if r.isSame(poi)]
        if same_pois:
            category_results_hash[category]['no_change'].append((poi, same_pois[0]))
            used_pois.add(same_pois[0])
            continue
        closest_similar = find_nearest_poi(poi_collection, poi, used_radius)
        category_results_hash[category]['similar'].append((poi, closest_similar))
        used_pois.add(closest_similar)

    print("First pass completed. Now checking follow-up POIs...")
    # Second pass: check the follow-up POIs against the remaining POIs in the collection
    unused_pois = [poi for poi in poi_list if poi not in used_pois]
    unused_collection = POICollection(unused_pois)
    used_analog_pois = set()

    for poi in followup_pois:
        # use a much smaller radius to find if the POI has truly changed
        related_pois = unused_collection.query(poi.latlng, radius=FOLLOWUP_RADIUS)
        if not related_pois:
            category_results_hash[poi.category]['vacant'].append((poi, None))
            continue
        closest_analogs = find_nearest_poi(unused_collection, poi, FOLLOWUP_RADIUS, all_pois=True)
        found = False
        for new_poi, _ in closest_analogs:
            if new_poi not in used_analog_pois:
                category_results_hash[poi.category]['analog'].append((poi, new_poi))
                used_analog_pois.add(new_poi)
                found = True
                continue
        if not found:
            category_results_hash[poi.category]['vacant'].append((poi, None))

    summary_hash = aggregate_results(category_results_hash)
    full_output_file_name = f"poi_relation_output_{check_names_list}_to_{csv_list}.txt"

    with open(full_output_file_name, 'w', encoding='utf-8') as f:
        f.write("Results:\n")
        f.write(f"Radius: {radius} m\n")
        f.write(f"No change POIs: {len(summary_hash['no_change'])}\n")
        f.write(f"Similar POIs: {len(summary_hash['similar'])}\n")
        f.write(f"Analog POIs: {len(summary_hash['analog'])}\n")
        f.write(f"Vacant POIs: {len(summary_hash['vacant'])}\n")
        f.write(f"Per Category Results:\n\n")
        for category, results in category_results_hash.items():
            f.write(f"Category: {category}\n")
            f.write(f"No change: {len(results['no_change'])}\n")
            f.write(f"Similar: {len(results['similar'])}\n")
            f.write(f"Analog: {len(results['analog'])}\n")
            # break out analog results
            f.write(f"Analog categories:\n")
            analog_categories = count_categories_in_related(results['analog'])
            for analog_category, count in analog_categories.items():
                f.write(f"  {analog_category}: {count}\n")
            f.write(f"Vacant: {len(results['vacant'])}\n")
            f.write(f"Multiple: {len(results['multiple'])}\n\n")
        f.write("Detailed Results:\n\n")
        f.write("No change POIs:\n")
        for poi, related in summary_hash['no_change']:
            f.write(f"{poi} in {check_names_list} is unchanged with {related} in {csv_list}\n")

        f.write("\nSimilar POIs:\n")
        for poi, related in summary_hash['similar']:
            f.write(f"{poi} in {check_names_list} is similar to {related} in {csv_list}\n")

        f.write("\nAnalog POIs:\n")
        for poi, related in summary_hash['analog']:
            f.write(f"{poi} in {check_names_list} is analog to {related} in {csv_list}\n")

        f.write("\nVacant POIs:\n")
        for poi, _ in summary_hash['vacant']:
            f.write(f"{poi} in {check_names_list} has no related POI in {csv_list}\n")

    print("Results:")
    print(f"No change POIs: {len(summary_hash['no_change'])}")
    print(f"Similar POIs: {len(summary_hash['similar'])}")
    print(f"Analog POIs: {len(summary_hash['analog'])}")
    print(f"Vacant POIs: {len(summary_hash['vacant'])}")

if __name__ == "__main__":
    main()