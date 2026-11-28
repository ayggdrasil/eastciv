"""Region profiles: one module per map (which countries, projection, hex size, naming fixes).

core/region.py loads the profile named by the EASTCIV_REGION environment variable (the CLI's --region flag sets it).
"""

ALL = ["world", "neasia", "seasia", "southasia", "europe", "mideast", "africa"]
