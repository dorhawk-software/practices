"""check-version's reading half (common/releases.md, "Every version is semver"): every version a project writes is
MAJOR.MINOR.PATCH, the product's own versions agree, a release commit's subject and a tag say X.Y.Z. Python 3,
standard library only.

  version-audit.py files LIST AGREE    LIST: the tracked paths, one a line; AGREE: the paths that must agree
  version-audit.py list LIST           each version found, with where (for adoption)
  version-audit.py message FILE DIFF PRODUCT   a release commit's subject is "<Product> X.Y.Z"; DIFF: the staged
                                               changelogs' diff; PRODUCT: VERSION_PRODUCT, or empty
  version-audit.py tag NAME            a version tag is vX.Y.Z or vX.Y.Z+N (or a major alias vN)
"""
import json
import re
import sys

sys.dont_write_bytecode = True
RULE = 'common/releases.md, "Every version is semver"'
# semver.org 2.0.0's core and pre-release (1.0.0-rc.1); a build only as +N, the kit's one use of build metadata.
IDENT = r'(?:0|[1-9]\d*|\d*[A-Za-z-][0-9A-Za-z-]*)'
SEMVER = re.compile(r'(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-' + IDENT + r'(?:\.' + IDENT + r')*)?(?:\+[1-9]\d*)?')
MARK = re.compile(r'practices-allow version:\s*\S+(?:\s+\S+){2,}')
# A value that names another (a build setting, a variable, the workspace's) is not a version written here.
NAMED = re.compile(r'[$@{%]|^workspace$')
# A release commit adds one version's section to a changelog that was there: Unreleased turned into it, or (keep a
# changelog) a "## [1.0.0] - date" added below a kept "## [Unreleased]". A heading only rewritten (its date) adds no
# version; a changelog added whole (a project's first commit, an import) or several sections at once is no release.
ADDED = re.compile(r'^\+#{1,3}\s+\[?v?(\d[^\s\])]*)', re.M)
REMOVED = re.compile(r'^-#{1,3}\s+\[?v?(\d[^\s\])]*)', re.M)
# The product's name in a release subject, when VERSION_PRODUCT doesn't give it: capitalised words, nothing else.
NAME = re.compile(r'[A-Z][\w.-]*(?: [A-Z][\w.-]*)*')


def fix(value):
    """What a two-part or one-part version becomes; for anything else, the form."""
    bare = value[1:] if value[:1] in 'vV' else value
    bare, plus, build = bare.partition('+')
    build = plus + build if re.fullmatch(r'[1-9]\d*', build) else ''
    m = re.fullmatch(r'(\d+)(?:\.(\d+))?', bare)
    if m:
        return f"write {int(m.group(1))}.{int(m.group(2) or 0)}.0{build}"
    m = re.fullmatch(r'(\d+\.\d+\.\d+)\.?(a|b|rc|alpha|beta|dev)\.?(\d+)', bare)
    if m:  # Python's own spelling (PEP 440), which semver doesn't read
        word = {'a': 'alpha', 'b': 'beta'}.get(m.group(2), m.group(2))
        return f"write {m.group(1)}-{word}.{m.group(3)}{build} (Python's tools read it too)"
    return "write MAJOR.MINOR.PATCH, a pre-release as 1.4.0-rc.1, a build only as +N (1.4.0+2)"


def toml_versions(text, sections):
    """`version = "…"` in the named [sections] of a TOML file."""
    out, here = [], None
    for n, line in enumerate(text.split('\n'), 1):
        head = re.match(r'\s*\[([^\]]+)\]', line)
        if head:
            here = head.group(1).strip()
            continue
        m = re.match(r'\s*version\s*=\s*["\']([^"\']*)["\']', line)
        if m and here in sections:
            out.append((n, m.group(1)))
    return out


def json_line(text, value):
    for n, line in enumerate(text.split('\n'), 1):
        if re.search(r'"version"\s*:\s*"' + re.escape(value) + '"', line):
            return n
    return 1


def json_versions(text, path):
    try:
        data = json.loads(text)
    except ValueError:
        return []
    if not isinstance(data, dict):
        return []
    found = []
    if isinstance(data.get('version'), str):
        found.append(data['version'])
    expo = data.get('expo')
    if path.endswith('app.json') and isinstance(expo, dict) and isinstance(expo.get('version'), str):
        found.append(expo['version'])
    return [(json_line(text, v), v) for v in found]


def regex_versions(text, pattern):
    out = []
    for n, line in enumerate(text.split('\n'), 1):
        for m in re.finditer(pattern, line):
            out.append((n, m.group(1).strip().strip('"\'')))
    return out


def plist_versions(text):
    out = []
    lines = text.split('\n')
    for n, line in enumerate(lines, 1):
        if '<key>CFBundleShortVersionString</key>' in line:
            rest = line.split('</key>', 1)[1] + (lines[n] if n < len(lines) else '')
            m = re.search(r'<string>([^<]*)</string>', rest)
            if m:
                out.append((n, m.group(1).strip()))
    return out


def changelog_versions(text):
    """A changelog's release headings: "## 1.2.0", "## [1.2.0] - date", "## v1.2.0 (date)"."""
    return regex_versions(text, r'^#{1,3}\s+\[?(v?\d[\w.+-]*)\]?(?=[\s(]|$)')


def versions(path, text):
    name = path.rsplit('/', 1)[-1]
    if name == 'Cargo.toml':
        return toml_versions(text, ('package', 'workspace.package'))
    if name == 'pyproject.toml':
        return toml_versions(text, ('project', 'tool.poetry'))
    if name in ('package.json', 'plugin.json', 'app.json'):
        return json_versions(text, path)
    if name == 'project.pbxproj':
        return regex_versions(text, r'\bMARKETING_VERSION\s*=\s*("[^"]*"|[^;]*);')
    if name in ('project.yml', 'project.yaml'):
        return regex_versions(text, r'\b(?:MARKETING_VERSION|CFBundleShortVersionString)\s*:\s*(\S+)')
    if name.endswith('Info.plist'):
        return plist_versions(text)
    if name.endswith('.xcconfig'):
        return regex_versions(text, r'^\s*MARKETING_VERSION\s*=\s*([^/\s]+)')
    if name in ('build.gradle', 'build.gradle.kts'):
        return regex_versions(text, r'\bversionName\s*=?\s*("[^"]*"|\'[^\']*\')')
    if name == 'pubspec.yaml':
        return regex_versions(text, r'^version:\s*(\S+)')
    if name == 'CHANGELOG.md':
        return changelog_versions(text)
    return []


def read(path):
    try:
        with open(path, encoding='utf-8') as f:
            return f.read()
    except (OSError, UnicodeDecodeError):
        return None


def found(paths):
    """Every version the files write: (path, line, value), a value that names another left out."""
    for path in paths:
        text = read(path)
        if text is None:
            continue
        lines = text.split('\n')
        for n, value in versions(path, text):
            if not value or NAMED.search(value):
                continue
            near = '\n'.join(lines[max(0, n - 2):n])
            if MARK.search(near):
                continue
            yield path, n, value


def core(value):
    """The version without its build metadata: 1.4.0+2 and 1.4.0 are the same release."""
    return value.split('+', 1)[0]


def audit_files(paths, agree):
    bad = 0
    entries = list(found(paths))
    seen, written = [], set()
    for path, n, value in entries:
        written.add(path)
        changelog = path.rsplit('/', 1)[-1] == 'CHANGELOG.md'
        if changelog and value.startswith('v') and SEMVER.fullmatch(value[1:]):
            value = value[1:]
        if not SEMVER.fullmatch(value):
            print(f'{path}:{n}: the version "{value}" isn\'t MAJOR.MINOR.PATCH: {fix(value)} ({RULE}).')
            bad += 1
        elif path in agree and not (changelog and path in {s[0] for s in seen}):
            seen.append((path, n, value))  # a changelog agrees by its newest section
    cores = sorted({core(v) for _, _, v in seen})
    if len(cores) > 1:
        print(f'The product\'s versions (VERSION_FILES) disagree: {", ".join(cores)}. Set each to the release\'s ({RULE}):')
        for path, n, value in seen:
            print(f'  {path}:{n}: {value}')
        bad += 1
    for p in agree:
        if p not in written:
            print(f'{p}: VERSION_FILES names it, and it holds no version check-version reads: '
                  'take it out of VERSION_FILES, or name the file that holds the version.')
            bad += 1
    return bad


def subject(path):
    with open(path, encoding='utf-8') as f:
        for line in f:
            if not line.startswith('#') and line.strip():
                return line.rstrip('\n')
    return ''


def released(diff, product, text):
    """The version a release commit releases, or None when the commit isn't one: the staged changelog turns its
    Unreleased section into a version's, or the subject is the product's name and what looks like a version."""
    kept = '\n'.join(part for part in re.split(r'(?m)^(?=diff --git )', diff)
                     if not re.search(r'(?m)^new file mode', part))
    gone = set(REMOVED.findall(kept))
    new = {version for version in ADDED.findall(kept) if version not in gone}
    if len(new) == 1:
        return new.pop()
    if product:
        m = re.fullmatch(re.escape(product) + r' (v?\d\S*)', text)
        if m:
            return ''
    return None


def audit_message(path, diff_path, product):
    s = subject(path)
    with open(diff_path, encoding='utf-8', errors='replace') as f:
        heading = released(f.read(), product, s)
    if heading is None:
        return 0
    m = re.fullmatch(r'(.+) (\S+)', s)
    value = m.group(2) if m else ''
    name = product or (m.group(1) if m and NAME.fullmatch(m.group(1)) else '<Product>')
    if not m or (product and m.group(1) != product) or not (product or NAME.fullmatch(m.group(1))):
        print(f'check-version: a release commit\'s subject is "{name} X.Y.Z" and nothing else, not "{s}" ({RULE}).')
        return 1
    if value[:1] in 'vV' and SEMVER.fullmatch(value[1:]):
        print(f'check-version: a release commit\'s subject is "<Product> X.Y.Z", without the v: "{name} {value[1:]}" ({RULE}).')
        return 1
    if not SEMVER.fullmatch(value):
        print(f'check-version: the release commit "{s}" names the version "{value}", which isn\'t MAJOR.MINOR.PATCH: '
              f'{fix(value)} in the subject, the tag and every file ({RULE}).')
        return 1
    if heading and heading != value:
        print(f'check-version: the release commit "{s}" names {value}, and its changelog\'s new section {heading}: '
              f'one version in both ({RULE}).')
        return 1
    return 0


def audit_tag(name):
    """A tag that names a version (it starts with a digit, or v and a digit) is vX.Y.Z or vX.Y.Z+N, or a major alias
    vN: a pointer GitHub Actions read, not a version. Other tags (visual-baseline) aren't versions."""
    if not re.match(r'[vV]?\d', name):
        return 0
    if name[0] == 'v' and (SEMVER.fullmatch(name[1:]) or re.fullmatch(r'0|[1-9]\d*', name[1:])):
        return 0
    print(f'check-version: the tag {name} isn\'t vX.Y.Z (or vX.Y.Z+N, another build of it): {fix(name)}, '
          f'as v… (a major alias vN, which GitHub Actions read, passes; {RULE}).')
    return 1


def paths_of(path):
    with open(path, encoding='utf-8') as f:
        return [line.rstrip('\n') for line in f if line.strip()]


def main(argv):
    mode = argv[1] if len(argv) > 1 else ''
    if mode == 'files' and len(argv) == 4:
        return 1 if audit_files(paths_of(argv[2]), argv[3].split()) else 0
    if mode == 'list' and len(argv) == 3:
        for path, n, value in found(paths_of(argv[2])):
            print(f'{path}:{n}\t{value}\t{"semver" if SEMVER.fullmatch(value) else fix(value)}')
        return 0
    if mode == 'message' and len(argv) == 5:
        return audit_message(argv[2], argv[3], argv[4])
    if mode == 'tag' and len(argv) == 3:
        return audit_tag(argv[2])
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
