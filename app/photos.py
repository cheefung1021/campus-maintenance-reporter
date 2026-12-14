"""Campus photographs used around the student pages.

Each photo is served from app/static/img/<file> when that file exists (your own or your group's
photos go there). Until then the page loads the same picture from Wikimedia Commons.
All three are licensed CC BY-SA, so the footer carries one credit line.
"""
import os

from flask import url_for

IMG_DIR = os.path.join(os.path.dirname(__file__), "static", "img")

PHOTOS = {
    "hero": {
        "file": "campus-new-building.jpg",
        "remote": "https://upload.wikimedia.org/wikipedia/commons/thumb/8/8a/"
                  "Cmglee_Sunway_University_new_building.jpg/1920px-Cmglee_Sunway_University_new_building.jpg",
        "alt": "The newer Sunway University building seen from the campus grounds",
    },
    "grounds": {
        "file": "campus-original-building.jpg",
        "remote": "https://upload.wikimedia.org/wikipedia/commons/thumb/0/09/"
                  "Cmglee_Sunway_University_old_building.jpg/1920px-Cmglee_Sunway_University_old_building.jpg",
        "alt": "The original Sunway University building and its front drive",
    },
    "hall": {
        "file": "campus-hall.jpg",
        "remote": "https://upload.wikimedia.org/wikipedia/commons/b/b3/Sunway_University_Hall.jpg",
        "alt": "Sunway University Hall",
    },
}

CREDIT = "Campus photographs by Cmglee and T88288 via Wikimedia Commons, CC BY-SA"


def photo(name):
    """Returns {"src", "alt"} for a named photo: the local file if present, otherwise the Commons copy."""
    p = PHOTOS[name]
    if os.path.isfile(os.path.join(IMG_DIR, p["file"])):
        src = url_for("static", filename="img/" + p["file"])
    else:
        src = p["remote"]
    return {"src": src, "alt": p["alt"]}
