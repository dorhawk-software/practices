"""check-design's reading half (python3, no packages): is the project's
DESIGN.md there, and does its front matter declare the design?

  design-audit.py --ui FILE --design PATH [--tracked yes|no]

--ui names a file listing the project's UI files, one per line; --design is
the DESIGN.md to read ("" when none was found); --tracked no when a commit
is being made and git doesn't hold the file. Exit 0 when it passes, 1 with
the findings, 2 when it can't read what it was given.

The front matter is the YAML between the first two --- lines (Google's
DESIGN.md format). It is read as the format writes it: `key: value` lines,
nested by indentation, each key's entries at the indentation of its first;
a flow map or list counts as one value, an empty one ({}, [], ~, null, "")
as none. It must hold name: and the maps colors:, typography:, spacing:
and rounded:, each with at least one token.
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
EMPTY = {"", "{}", "[]", "~", "null", '""', "''"}


def front_matter(text):
    """The lines between the first two --- lines, or None when there is none."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    for i, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            return lines[1:i]
    return None


def inline(value):
    """1 for a value on the key's own line, 0 for none or an empty one."""
    value = value.split(" #", 1)[0].strip()
    if value.startswith("#"):
        value = ""
    return 0 if value in EMPTY else 1


def top_keys(lines):
    """Each top-level key, with how many entries nested under it (or 1 for an inline value)."""
    keys = {}
    current = None
    width = None  # the indentation of the current key's first entry
    for line in lines:
        line = line.replace("\t", "    ")
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line[0] not in " -":
            key, sep, value = line.partition(":")
            if not sep:
                raise ValueError(f"`{line.strip()}` is not `key: value`")
            current, width = key.strip(), None
            keys[current] = inline(value)
            continue
        if current is None:
            raise ValueError(f"`{line.strip()}` is indented under no key")
        indent = len(line) - len(line.lstrip())
        if width is None:
            width = indent
        if indent == width:
            keys[current] += 1
    return keys


def findings(ui, design):
    count = len(ui)
    files = f"{count} file{'s' if count != 1 else ''}"
    shown = ", ".join(ui[:SHOWN]) + (f" and {count - SHOWN} more" if count > SHOWN else "")
    if not design or not os.path.isfile(design):
        return [f"no DESIGN.md (DESIGN.md, design/DESIGN.md or docs/DESIGN.md, or DESIGN_FILE), and the project "
                f"has a UI: {files}, {shown}. Fix: write DESIGN.md from the product's real design, with its "
                f"owner: its colours, type, spacing and radii as they are in the code; the format is in {EXAMPLE}. "
                "It can't be turned off in a project with a UI."]
    try:
        with open(design, encoding="utf-8-sig") as f:
            lines = front_matter(f.read())
    except UnicodeDecodeError:
        return [f"{design} isn't UTF-8 text. Fix: save it as UTF-8."]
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


def untracked(design):
    return [f"{design} isn't in git, so the commit holds no design source (an ignored or never-added file). "
            f"Fix: git add {design}, and take it out of .gitignore if it is there."]


def main(argv):
    opts = dict(zip(argv[1::2], argv[2::2]))
    if "--ui" not in opts or "--design" not in opts:
        print("usage: design-audit.py --ui FILE --design PATH", file=sys.stderr)
        return 2
    with open(opts["--ui"], encoding="utf-8") as f:
        ui = [x.strip() for x in f if x.strip()]
    found = findings(ui, opts["--design"])
    if not found and opts.get("--tracked") == "no":
        found = untracked(opts["--design"])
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
