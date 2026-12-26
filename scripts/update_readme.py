"""Refresh versions, stars and the release list in README.md. Standard library only."""
import json
import os
import re
import time
import urllib.request
from pathlib import Path

OWNER = "lingcang728"
# Repository -> display name. Add a line here to track another project.
REPOS = {
    "ZeppBridge": "ZeppBridge",
    "MouseInsight": "Mouse Insight",
    "ImmersiveReader": "ImmersiveReader",
    "KeyStats": "KeyStats",
}
SHOWN = 5
README = Path(__file__).resolve().parent.parent / "README.md"


def api(path):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-readme"}
    if token := os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(f"https://api.github.com/repos/{OWNER}/{path}", headers=headers)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                return json.load(response)
        except OSError:
            if attempt == 3:
                raise  # Fail the run and keep the old README rather than publish blanks.
            time.sleep(2**attempt)


def fill(text, name, body):
    tag = name.split(":")[0]
    pattern = re.compile(rf"(<!-- {re.escape(name)} -->).*?(<!-- /{tag} -->)", re.S)
    text, count = pattern.subn(lambda m: m[1] + body + m[2], text)
    if not count and tag == "releases":
        raise SystemExit("README.md is missing the releases markers")
    return text


def main():
    text = README.read_text(encoding="utf-8")
    latest = []
    for repo, label in REPOS.items():
        release = api(f"{repo}/releases/latest")
        # Some tags read "v1.2.0" and some "1.2.0".
        version = "v" + release["tag_name"].lstrip("v")
        text = fill(text, f"v:{repo}", f'<a href="{release["html_url"]}"><code>{version}</code></a>')
        latest.append((release["published_at"][:10], label, version, release["html_url"]))
    text = fill(text, "stars:ZeppBridge", f'★ {api("ZeppBridge")["stargazers_count"]}')
    latest.sort(reverse=True)
    rows = "\n".join(f"- [{label} {version}]({url}) · {date}" for date, label, version, url in latest[:SHOWN])
    text = fill(text, "releases", f"\n{rows}\n")
    README.write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
