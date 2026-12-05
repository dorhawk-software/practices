"""check-design's reading half (python3, no packages): is the project's
DESIGN.md there, and does its front matter declare the design?

  design-audit.py --ui FILE --design PATH

--ui names a file listing the project's UI files, one per line; --design is
the DESIGN.md to read ("" when none was found). Exit 0 when it passes, 1
with the findings, 2 when it can't read what it was given.

The front matter is the YAML between the first two --- lines (Google's
DESIGN.md format). It is read as the format writes it: `key: value` lines,
nested by indentation; lists and flow maps are taken as one value. It must
hold name: and the maps colors:, typography:, spacing: and rounded:, each
with at least one token.
"""
import os
import sys

RULE = ("A project with a UI has a DESIGN.md "
        "(.practices/docs/ui/design-before-build.md)")
WHY = ("Why: on 5 Dec 2026 an iOS app darkened its big button's orange for contrast, and its DESIGN.md had "
       "never listed that orange: the design source and the code had drifted, and no check could see it. "
       "The owner: \"once people upgrade to latest practices, absence of design.md is a fail and the "
       "project must define it\".")
MAPS = ("colors", "typography", "spacing", "rounded")
EXAMPLE = ".practices/docs/templates/DESIGN.md.example"
SHOWN = 3


def front_matter(text):
    """The lines between the first two --- lines, or None when there is none."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    for i, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            return lines[1:i]
    return None


def top_keys(lines):
    """Each top-level key, with how many entries nested under it (or 1 for an inline value)."""
    keys = {}
    current = None
    for line in lines:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line[0] not in " \t-":
            key, sep, value = line.partition(":")
            if not sep:
                raise ValueError(f"`{line.strip()}` is not `key: value`")
            current = key.strip()
            keys[current] = 1 if value.strip() else 0
        elif current is not None and line.startswith(("  ", "\t", "-")) and _direct(line, lines):
            keys[current] += 1
    return keys


def _direct(line, lines):
    """An entry one level in: indented by the map's first indentation."""
    width = len(line) - len(line.lstrip())
    first = next((len(x) - len(x.lstrip()) for x in lines if x.strip() and x[0] in " \t"), width)
    return width == first


def findings(ui, design):
    count = len(ui)
    files = f"{count} file{'s' if count != 1 else ''}"
    shown = ", ".join(ui[:SHOWN]) + (f" and {count - SHOWN} more" if count > SHOWN else "")
    if not design or not os.path.isfile(design):
        return [f"no DESIGN.md (DESIGN.md, design/DESIGN.md or docs/DESIGN.md, or DESIGN_FILE), and the project "
                f"has a UI: {files}, {shown}. Fix: write DESIGN.md from the product's real design, with its "
                f"owner: its colours, type, spacing and radii as they are in the code; the format is in {EXAMPLE}. "
                "It can't be turned off in a project with a UI."]
    with open(design, encoding="utf-8") as f:
        lines = front_matter(f.read())
    if lines is None:
        return [f"{design} has no front matter (a --- line first, the tokens, a --- line). Fix: start it with the "
                f"design's tokens as {EXAMPLE} does."]
    try:
        keys = top_keys(lines)
    except ValueError as e:
        return [f"{design}'s front matter doesn't read: {e}. Fix: write it as {EXAMPLE} does."]
    out = []
    if not keys.get("name"):
        out.append(f"{design}'s front matter has no name:. Fix: name: <the product>, its first line.")
    for key in MAPS:
        if not keys.get(key):
            out.append(f"{design}'s front matter declares no {key}:. Fix: a {key}: map with the tokens the code "
                       f"uses, each `name: value`, as {EXAMPLE} shows.")
    return out


def main(argv):
    opts = dict(zip(argv[1::2], argv[2::2]))
    if "--ui" not in opts or "--design" not in opts:
        print("usage: design-audit.py --ui FILE --design PATH", file=sys.stderr)
        return 2
    with open(opts["--ui"], encoding="utf-8") as f:
        ui = [x.strip() for x in f if x.strip()]
    found = findings(ui, opts["--design"])
    if not found:
        print(f"check-design: {opts['--design']} declares the design ({len(ui)} UI files).")
        return 0
    print(f"[design] {len(found)} finding{'s' if len(found) > 1 else ''}. Rule: {RULE}.")
    print(f"  {WHY}")
    for f in found:
        print(f"  - {f}")
    print(f"\ncheck-design: {len(ui)} UI file{'s' if len(ui) != 1 else ''}: {len(found)} finding{'s' if len(found) > 1 else ''}.")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
