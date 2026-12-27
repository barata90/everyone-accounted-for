"""Readable names. The files write everything in capitals, and the same office can have two names in two files."""

import re

DEPARTMENTS = {
    "NV": "Navy", "AR": "Army", "AF": "Air Force", "DD": "Other defense", "VA": "Veterans Affairs", "HS": "Homeland Security",
    "DJ": "Justice", "TR": "Treasury", "AG": "Agriculture", "HE": "Health", "IN": "Interior", "TD": "Transportation",
    "SZ": "Social Security", "CM": "Commerce", "NN": "Space (NASA)", "DN": "Energy", "EP": "Environment", "DL": "Labor", "ST": "State",
    "GS": "General Services", "HU": "Housing", "SB": "Small Business", "ED": "Education", "OM": "Personnel Management", "NU": "Nuclear Regulation",
}  # fmt: skip
OTHERS = "Small agencies"
ORDER = [*DEPARTMENTS.values(), OTHERS]

SHORT = {
    "VATA": "Veterans Health Administration", "ART2": "Army Transformation and Training Command", "ARAF": "Army Futures Command",
    "ARTC": "Army Training and Doctrine Command", "ARTA": "Army Recruiting and Cadet Command", "ARCE": "Army Corps of Engineers",
    "ARXA": "Army Installation Management Command", "NV25": "Naval Facilities Engineering Command", "NV52": "Navy Installations Command",
    "DD83": "Military Treatment Facilities", "DD16": "Defense Education Activity", "HSBC": "Transportation Security Administration",
    "DJ03": "Bureau of Prisons", "DJ09": "Offices of the U.S. Attorneys", "NV70": "U.S. Pacific Fleet", "NV60": "U.S. Fleet Forces Command",
    "CM63": "Census Bureau", "IN08": "Geological Survey", "IN27": "Marine Minerals Administration", "NN72": "Johnson Space Center",
    "NN76": "Kennedy Space Center", "NN62": "Marshall Space Flight Center", "NN51": "Goddard Space Flight Center", "NN10": "NASA Headquarters",
    "ARXC": "Army Sustainment Command", "ARXQ": "Army Joint Munitions Command", "ARAP": "Military Entrance Processing Command",
    "NV39": "Naval Information Warfare Systems Command", "NV12": "Navy Administration, Logistics and Operations",
    "VAEB": "VA Information and Technology", "VADG": "VA Acquisition, Logistics and Construction", "VADA": "VA Management Office",
    "SM03": "Smithsonian Institution", "FQ00": "Court Services and Offender Supervision", "ARX7": "Army Tank and Armament Command",
    "ARNG": "Army National Guard", "AFNG": "Air National Guard", "IN01": "Office of the Secretary of the Interior",
    "DD53": "Defense POW/MIA Accounting Agency",
}  # fmt: skip
UPPER = {"NASA", "U.S.", "US", "USAF", "DHS", "FBI", "VA", "II", "III", "NOAA", "HQ", "DHA", "IT", "HHS", "GSA", "FPAC", "JCS", "FMBTS"}
LOWER = {"of", "the", "and", "for", "in", "to", "on", "at", "by", "under", "or", "with", "from"}


def nice(name: str, code: str = "") -> str:
    """BUREAU OF LAND MANAGEMENT becomes Bureau of Land Management."""
    if code in SHORT:
        return SHORT[code]
    if code.endswith("**") or name in ("INVALID", "", None):
        return "Code that is not on the list"
    text = re.sub(r"\s*\([^)]*\)", "", name).replace("U. S.", "U.S.").replace("UNITED STATES", "U.S.").strip()
    text = re.sub(r"^HEADQUARTERS, (.+)$", r"\1 HEADQUARTERS", text)
    words = []
    for i, w in enumerate(text.split()):
        low = w.lower()
        if w.strip(",") in UPPER:
            words.append(w)
        elif low in LOWER and i:
            words.append(low)
        else:
            words.append("-".join("/".join(p if p in UPPER else p.capitalize() for p in part.split("/")) for part in w.split("-")))
    return " ".join(words)


def department(agency: str) -> str:
    return DEPARTMENTS.get(agency, OTHERS)
