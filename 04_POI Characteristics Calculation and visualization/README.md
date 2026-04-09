# How to run the scripts
`python [script name] [input files]`

Each script file documents what it expects as input.

# How to parse the data files
`python find_related_poi.py [end year txt] [start year txt] poi_config.json [radius in meters (optional)]`

The [year].txt files are lists of paths for data files for each year. These lists must be edited to match the paths of where the data files are placed.

For example, to analyze 2016 to 2025:
`python find_related_poi.py 2025.txt 2016.txt poi_config.json`

# Data file warnings
poi_relation_output_XXXX_to_XXXX.txt files are very large as they contain all the compared POI pairs.
Be careful when opening them.