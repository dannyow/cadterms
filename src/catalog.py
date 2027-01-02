"""Language registry, publication settings and catalogue schema."""
import json
import re
from pathlib import Path

NAME = "CADTerms"
BASE_URL = "https://cadterms.com/"
REPO_URL = "https://github.com/dannyow/cadterms"
FOLLOW_URL = "https://x.com/intent/follow?screen_name=dannyow"
LANGUAGES = (
    "en",
    "pl",
    "ja",
    "de",
    "ru",
)
# Section numbers with their terms in display order. Term numbers never change.
SECTIONS = json.loads(Path("src/sections.json").read_text())
IDS = tuple(k for ids in SECTIONS.values() for k in ids)
assert len(set(IDS)) == len(IDS), "a term is listed twice"
LABELS = "045 074 075 077 091 093 094 101 139 141 142 143 144 147 148 149 153 154 158 159 160".split()
UI = """language flag title description search filter all languages results none clear close
previous next reset download model still finish poster feature clash
missing home english listen theme light dark system credit follow follow_short updates""".split()


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate key {key}")
        result[key] = value
    return result


def keys(obj, required, path, optional=()):
    if not isinstance(obj, dict):
        raise ValueError(f"{path} expected an object")
    missing = set(required) - obj.keys()
    extra = obj.keys() - set(required) - set(optional)
    if missing or extra:
        raise ValueError(f"{path} missing keys {sorted(missing)}, extra keys {sorted(extra)}")


def strings(obj, required, path, optional=()):
    keys(obj, required, path, optional)
    for key in required:
        s = obj[key]
        if not isinstance(s, str) or not s.strip() or '\n' in s or '\u2014' in s:
            raise ValueError(f"{path}.{key} expected nonempty single-line text")


def check(data):
    keys(data, ["ui", "sections", "terms", "labels"], "locale")
    strings(data["ui"], UI, "ui")
    strings(data["sections"], SECTIONS, "sections")
    strings(data["labels"], LABELS, "labels")
    if not Path(f"src/flags/{data['ui']['flag']}.svg").exists():
        raise ValueError("ui.flag needs a matching drawing in src/flags/")
    credit = data["ui"]["credit"]
    if not (re.search(r"\[[^\]]+\]", credit) and all(t in credit for t in
            ["@dannyow", "@a28szk", "Daniel Owsianski", "Atsuya Suzuki", "Things, Inc."])):
        raise ValueError("ui.credit needs both authors, handles and a [sheet link]")
    keys(data["terms"], IDS, "terms")
    for k, item in data["terms"].items():
        strings(item, ["term", "definition"], f"terms.{k}", ["search"])
        aliases = item.get("search", [])
        if not isinstance(aliases, list) or not all(isinstance(a, str) and a.strip() for a in aliases):
            raise ValueError(f"terms.{k}.search expected a list of words")


def fallback(default, local):
    if isinstance(default, dict):
        return {**local, **{k: fallback(v, local.get(k)) for k, v in default.items()}} if local else default
    return local or default


def load(strict=True):
    paths = {Path(f"locales/{code}.json") for code in LANGUAGES}
    extra = set(Path("locales").glob("*.json")) - paths
    if extra:
        raise ValueError(f"Unregistered locales {extra}")
    result = {}
    for code in LANGUAGES:
        file = Path(f"locales/{code}.json")
        try:
            data = json.loads(file.read_text(encoding="utf-8"), object_pairs_hook=unique)
            if strict or code == "en":
                check(data)
            for key in ("description", "search"):
                if "{count}" not in data.get("ui", {}).get(key, "{count}"):
                    raise ValueError(f"ui.{key} needs {{count}} for the number of terms")
            result[code] = fallback(result["en"], data) if code != "en" else data
        except ValueError as e:
            raise ValueError(f"{file} {e}") from e
    for data in result.values():
        for key in ("description", "search"):
            data["ui"][key] = data["ui"][key].replace("{count}", str(len(IDS)))
    return result


if __name__ == "__main__":
    for lang, locale in load().items():
        print(lang, len(locale["terms"]), "terms and definitions")
