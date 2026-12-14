"""check-version's reading half (common/releases.md, "Every version is semver"): every version a project writes is
MAJOR.MINOR.PATCH, the product's own versions agree, a release commit's subject and a tag say X.Y.Z. Python 3,
standard library only.

  version-audit.py files LIST AGREE    LIST: the tracked paths, one a line; AGREE: the paths that must agree
  version-audit.py list LIST           each version found, with where (for adoption)
  version-audit.py message FILE        a release commit's subject is "<Product> X.Y.Z"
  version-audit.py tag NAME            a tag is vX.Y.Z or vX.Y.Z+N (or a major alias vN)
"""
import json
import re
import sys

sys.dont_write_bytecode = True
RULE = 'common/releases.md, "Every version is semver"'
SEMVER = re.compile(r'(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?')
MARK = re.compile(r'practices-allow version:\s*\S+(?:\s+\S+){2,}')
# A value that names another (a build setting, a variable, the workspace's) is not a version written here.
NAMED = re.compile(r'[$@{%]|^workspace$')
# A release commit's subject: one to three capitalised words, then what looks like a version, and nothing else.
RELEASE = re.compile(r'^((?:[A-Z][\w-]*)(?: [A-Z][\w-]*){0,2}) (v?\d[\w.+-]*)$')


def fix(value):
    """What a two-part or one-part version becomes; for anything else, the form."""
    bare = value[1:] if value[:1] in 'vV' else value
    bare, plus, build = bare.partition('+')
    m = re.fullmatch(r'(\d+)(?:\.(\d+))?', bare)
    if m:
        return f"write {int(m.group(1))}.{int(m.group(2) or 0)}.0{plus}{build}"
    return "write MAJOR.MINOR.PATCH, a build only as +N (1.4.0+2)"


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
    if name == 'Info.plist':
        return plist_versions(text)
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


def audit_message(path):
    s = subject(path)
    m = RELEASE.match(s)
    if not m or SEMVER.fullmatch(m.group(2)):
        return 0
    value = m.group(2)
    if value[:1] == 'v' and SEMVER.fullmatch(value[1:]):
        print(f'check-version: a release commit\'s subject is "<Product> X.Y.Z", without the v: "{m.group(1)} {value[1:]}" ({RULE}).')
    else:
        print(f'check-version: the release commit "{s}" names the version "{value}", which isn\'t MAJOR.MINOR.PATCH: {fix(value)} '
              f'in the subject, the tag and every file ({RULE}).')
    return 1


def audit_tag(name):
    if not name.startswith('v'):
        return 0
    value = name[1:]
    if SEMVER.fullmatch(value) or re.fullmatch(r'[1-9]\d*|0', value):
        return 0
    print(f'check-version: the tag {name} isn\'t vX.Y.Z (or vX.Y.Z+N, another build of it): {fix(value)}, as v… '
          f'(a major alias vN, which GitHub Actions read, passes; {RULE}).')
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
    if mode == 'message' and len(argv) == 3:
        return audit_message(argv[2])
    if mode == 'tag' and len(argv) == 3:
        return audit_tag(argv[2])
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
