#!/usr/bin/env python3
"""Download Python-in-the-browser (Pyodide) once, for the 🕹️ Arcade's backup copy.

Games load Python from the jsDelivr CDN. If a school's web filter blocks it, the
game box loads this copy from the class laptop instead. About 12 MB, saved in
pyodide/ next to server.py (git ignores it). Run it once, at home or school:

    python3 tools/get_pyodide.py
"""
import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pixel_arcade       # noqa: E402

HERE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pyodide")


def main():
    os.makedirs(HERE, exist_ok=True)
    for name in pixel_arcade.PYODIDE_FILES:
        url = pixel_arcade.PYODIDE_CDN + name
        print(f"Getting {name} ...", end=" ", flush=True)
        data = urllib.request.urlopen(url, timeout=120).read()
        with open(os.path.join(HERE, name + ".part"), "wb") as f:
            f.write(data)
        os.replace(os.path.join(HERE, name + ".part"), os.path.join(HERE, name))
        print(f"{len(data) // 1024} KB")
    print(f"Done. Restart server.py and the Arcade has a backup copy of Python in {HERE}")


if __name__ == "__main__":
    main()
