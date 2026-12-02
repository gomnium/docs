from datetime import date
import json


def roadmap_config(path):
    """Convert dated JSON entries into ordered Zensical template data."""
    rows = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(rows, list):
        raise ValueError(f"{path}: expected a JSON array")
    milestones = []
    for index, row in enumerate(rows, start=1):
        fields = ("date", "title", "description")
        if not isinstance(row, dict) or not all(
            isinstance(row.get(key), str) and row[key].strip() for key in fields
        ):
            raise ValueError(f"{path}: entry {index} needs a date, title and description")
        try:
            target = date.fromisoformat(row["date"])
            if target.isoformat() != row["date"]:
                raise ValueError
        except ValueError as error:
            raise ValueError(f"{path}: entry {index} needs a YYYY-MM-DD date") from error
        values = {key: row[key] for key in fields}
        values["label"] = f"{target.day} {target:%b %Y}"
        block = "\n[[project.extra.roadmap]]\n" + "".join(
            f"{key} = {json.dumps(value, ensure_ascii=False)}\n" for key, value in values.items()
        )
        milestones.append((target, block))
    return "".join(block for _, block in sorted(milestones, key=lambda item: item[0]))
