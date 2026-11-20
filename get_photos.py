"""Downloads one photo for each food into the images folder. Run it once:

    python get_photos.py

Works with no setup (uses Wikipedia photos). For nicer photos, paste a free Pexels API key below
(sign up at https://www.pexels.com/api/ and copy the key). Photo credits are saved in images/CREDITS.txt.
"""
import os
import sys
import time
import requests

PEXELS_KEY = ""          # optional: put your Pexels API key between the quotes

# file name (must match the app): (Pexels search words, Wikipedia article title)
ITEMS = {
    "rice": ("raw rice grains", "Rice"),
    "wheat-flour": ("wheat flour", "Flour"),
    "potato": ("potatoes", "Potato"),
    "lentils-masur": ("red lentils", "Lentil"),
    "eggs": ("eggs", "Egg as food"),
    "chicken": ("raw chicken meat", "Chicken as food"),
    "fish": ("fresh fish", "Pangasius"),
    "soybean-oil": ("cooking oil bottle", "Soybean oil"),
    "sugar": ("sugar", "Sugar"),
    "onion": ("onions", "Onion"),
    "garlic": ("garlic", "Garlic"),
    "green-chili": ("green chili peppers", "Chili pepper"),
    "red-spinach": ("red spinach amaranth", "Amaranthus tricolor"),
    "malabar-spinach": ("malabar spinach", "Basella alba"),
    "green-papaya": ("green papaya", "Papaya"),
    "bottle-gourd": ("bottle gourd", "Calabash"),
    "snake-gourd": ("snake gourd", "Trichosanthes cucumerina"),
}
HEAD = {"User-Agent": "BazarBondhu-student-project/1.0 (educational use)"}
FORCE = "--force" in sys.argv


def from_pexels(query):
    r = requests.get("https://api.pexels.com/v1/search", headers={"Authorization": PEXELS_KEY},
                     params={"query": query, "per_page": 1, "orientation": "landscape"}, timeout=20)
    r.raise_for_status()
    photos = r.json().get("photos", [])
    if not photos:
        return None
    p = photos[0]
    return p["src"]["landscape"], f"Photo by {p['photographer']} on Pexels: {p['url']}"


def from_wikipedia(title):
    r = requests.get("https://en.wikipedia.org/w/api.php", headers=HEAD, timeout=20,
                     params={"action": "query", "titles": title, "prop": "pageimages", "format": "json",
                             "pithumbsize": 600, "redirects": 1})
    r.raise_for_status()
    for page in r.json()["query"]["pages"].values():
        if "thumbnail" in page:
            return page["thumbnail"]["source"], f"Wikipedia: https://en.wikipedia.org/wiki/{title.replace(' ', '_')}"
    return None


def already_have(name):
    return any(os.path.exists(os.path.join("images", f"{name}.{e}")) for e in ("jpg", "jpeg", "png", "webp"))


def main():
    os.makedirs("images", exist_ok=True)
    credits = []
    for name, (query, title) in ITEMS.items():
        if already_have(name) and not FORCE:
            print(f"skip   {name} (already there)")
            continue
        found = None
        try:
            if PEXELS_KEY:
                found = from_pexels(query)
            if not found:
                found = from_wikipedia(title)
            if not found:
                print(f"none   {name}: no photo found")
                continue
            url, credit = found
            ext = url.split("?")[0].rsplit(".", 1)[-1].lower()
            if ext not in ("jpg", "jpeg", "png", "webp"):
                print(f"skip   {name}: unsupported type .{ext}")
                continue
            img = requests.get(url, headers=HEAD, timeout=30)
            img.raise_for_status()
            with open(os.path.join("images", f"{name}.{ext}"), "wb") as f:
                f.write(img.content)
            credits.append(f"{name}: {credit}")
            print(f"saved  {name}.{ext}")
        except Exception as e:
            print(f"failed {name}: {e}")
        time.sleep(0.5)
    if credits:
        with open(os.path.join("images", "CREDITS.txt"), "a", encoding="utf8") as f:
            f.write("\n".join(credits) + "\n")
    print("Done. Refresh the app to see the photos.")


if __name__ == "__main__":
    main()
