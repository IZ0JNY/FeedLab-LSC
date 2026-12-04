"""Ready-made FeedLab projects in the public GitHub repository (folder projects/): list and download them.
Network errors are raised to the caller (the app shows a message and the plain link)."""
from __future__ import annotations

import json
import urllib.parse
import urllib.request

REPO = "IZ0JNY/FeedLab-LSC"
BRANCH = "main"
FOLDER = "projects"
PAGE = f"https://github.com/{REPO}/tree/{BRANCH}/{FOLDER}"
_TREE = f"https://api.github.com/repos/{REPO}/git/trees/{BRANCH}?recursive=1"
_RAW = f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/"


def _get(url: str, timeout: float) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "FeedLab", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def list_projects(timeout: float = 10, fetch=None) -> list[dict]:
    """[{path, name, folder, pdf, step}] for every projects/**/*.feedlab.json, sorted by path."""
    tree = json.loads((fetch or _get)(_TREE, timeout))
    paths = {t["path"] for t in tree.get("tree", []) if t.get("type") == "blob"}
    out = []
    for p in sorted(paths):
        if p.startswith(FOLDER + "/") and p.endswith(".feedlab.json"):
            stem = p[: -len(".feedlab.json")]
            out.append({"path": p, "name": p.rsplit("/", 1)[-1], "folder": p[len(FOLDER) + 1:].rsplit("/", 1)[0] if "/" in p[len(FOLDER) + 1:] else "",
                        "pdf": raw_url(stem + ".pdf") if stem + ".pdf" in paths else None,
                        "step": raw_url(stem + ".step") if stem + ".step" in paths else None})
    return out


def raw_url(path: str) -> str:
    return _RAW + urllib.parse.quote(path)


def download(path: str, timeout: float = 20, fetch=None) -> bytes:
    return (fetch or _get)(raw_url(path), timeout)
