"""Check relative documentation links, templates and preview version."""
import re
from pathlib import Path

from build import VERSION


def main():
    for name in ["README.md", "CONTRIBUTING.md", "SECURITY.md", "CODE_OF_CONDUCT.md",
                 "CHANGELOG.md", "docs/releases.md", ".github/pull_request_template.md"]:
        path = Path(name)
        body = path.read_text(encoding="utf8")
        if not body.strip() or "SideSeat" in body:
            raise ValueError(name)
        for link in re.findall(r'(?:\]\(|href="|src=")([^"\s)]+)', body):
            if link.startswith(("https://", "#")):
                continue
            if not (path.parent / link.split("#")[0]).is_file():
                raise ValueError(f"{path}: broken link {link}")
    if f"## v{VERSION}" not in Path("CHANGELOG.md").read_text(encoding="utf8"):
        raise ValueError("Missing release notes")
    if len(list(Path(".github/ISSUE_TEMPLATE").glob("*.yml"))) < 4:
        raise ValueError("Missing issue forms")


if __name__ == "__main__":
    main()
