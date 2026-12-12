"""Apply icons to projects explicitly registered in the running local prototype."""
import json
from urllib.request import urlopen

from projectbench.folder_icons import apply_folder_icons


def main():
    offset = 0
    while True:
        with urlopen(f"http://127.0.0.1:8765/api/v1/projects?limit=1000&offset={offset}", timeout=10) as response:
            page = json.load(response)
        for project in page["items"]:
            try:
                result = apply_folder_icons(project["root_path"])
            except (OSError, ValueError) as exc:
                result = {"error": str(exc)}
            print(json.dumps({"project": project["name"], **result}, ensure_ascii=False))
        offset += len(page["items"])
        if not page["items"] or offset >= page["total"]:
            break


if __name__ == "__main__":
    main()
