from datetime import date
import json


def read_milestones(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    milestones = []
    for item in data["milestones"] if data["enabled"] else []:
        if item.get("done"):
            continue
        if "date" in item:
            target = date.fromisoformat(item["date"])
            item["label"] = f"{target.day} {target:%b %Y}"
        milestones.append(item)
    return sorted(milestones, key=lambda item: item.get("date", "9999-12-31"))
