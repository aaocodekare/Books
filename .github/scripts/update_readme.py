import os
import re
from pathlib import Path
from urllib.parse import quote


START_MARKER = "<!-- BEGIN AUTO-GENERATED BOOK INDEX -->"
END_MARKER = "<!-- END AUTO-GENERATED BOOK INDEX -->"


def escape_markdown(text):
    return re.sub(r"([\\`*_{}\[\]<>])", r"\\\1", text)


def build_index(root):
    books_dir = root / "Books"
    if not books_dir.is_dir():
        raise FileNotFoundError(f"Books directory not found: {books_dir}")

    repository = os.environ.get("GITHUB_REPOSITORY", "aaocodekare/Books")
    branch = quote(os.environ.get("GITHUB_REF_NAME", "main"), safe="/")
    files = sorted(
        (path for path in books_dir.rglob("*") if path.is_file()),
        key=lambda path: path.as_posix().casefold(),
    )
    grouped_files = {}

    for path in files:
        relative_path = path.relative_to(books_dir)
        category = relative_path.parts[0] if len(relative_path.parts) > 1 else "General"
        subsection = relative_path.parts[1:-1]
        grouped_files.setdefault((category, subsection), []).append(relative_path)

    lines = [f"*{len(files)} resources, grouped by folder.*", ""]
    current_category = None
    for category, subsection in sorted(
        grouped_files,
        key=lambda group: (group[0].casefold(), tuple(part.casefold() for part in group[1])),
    ):
        if category != current_category:
            lines.extend((f"### {escape_markdown(category)}", ""))
            current_category = category
        if subsection:
            heading = " / ".join(escape_markdown(part) for part in subsection)
            lines.extend((f"#### {heading}", ""))

        for relative_path in grouped_files[(category, subsection)]:
            repository_path = (Path("Books") / relative_path).as_posix()
            url_path = quote(repository_path, safe="/")
            url = f"https://github.com/{repository}/blob/{branch}/{url_path}"
            lines.append(f"- [{escape_markdown(relative_path.name)}]({url})")
        lines.append("")

    if not files:
        lines.extend(("_No resources have been added yet._", ""))

    return "\n".join(lines).rstrip()


def update_readme(root):
    readme_path = root / "README.md"
    readme = readme_path.read_text(encoding="utf-8")
    if readme.count(START_MARKER) != 1 or readme.count(END_MARKER) != 1:
        raise ValueError("README.md must contain exactly one pair of resource index markers")

    before, remainder = readme.split(START_MARKER, 1)
    _, after = remainder.split(END_MARKER, 1)
    updated = (
        f"{before}{START_MARKER}\n"
        f"{build_index(root)}\n"
        f"{END_MARKER}{after}"
    )
    if updated != readme:
        readme_path.write_text(updated, encoding="utf-8")


if __name__ == "__main__":
    update_readme(Path(__file__).resolve().parents[2])
