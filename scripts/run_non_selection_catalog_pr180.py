"""Publish the disjoint catalog with the two composed enum guard admissions."""

from scripts.run_non_selection_catalog_pr176 import main

EXPECTED = {
    "core": (2594, 2434, 160, 74, 927, "5192160d9546b4bb584b29d77a00aebcec3b026b179628d5c82c1dd29c1e4025"),
    "alu": (133, 118, 15, 3, 13, "afc720fc76e3ca6debb627079eb5ee48464680d1bb7723abb909450f883f3518"),
}


if __name__ == "__main__":
    main(pr=180, contracts=(*range(157, 176), 179), expected_catalogs=EXPECTED)
