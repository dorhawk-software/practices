"""check-contracts' reading half (common/simple-code.md, "Trust the contract"). Python 3, standard library only.

Two layers. First, what the compilers and linters can prove: each language's rule against a condition its types
already settle is on, as an error. Then what only a reader sees: for each code file, the contracts of what it
calls are gathered (the OpenAPI specification's schemas and operations it names, the doc comments and bodies of
the functions it calls elsewhere in the repository), and the claude CLI is asked, with read-only tools to look
further, which guards those contracts already rule out. The verdict is cached by the content's hash, so the same
code gets the same verdict and costs nothing the second time.

  contracts-audit.py --files LIST --all LIST --baseline FILE --cache DIR [--whole] [--write-baseline] [--settings-only]
"""
import concurrent.futures
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True   # nothing left beside the kit's scripts in a project
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import code_scan  # noqa: E402

RULE = "Trust the contract: never guard against what the called code already rules out"
DOC = "common/simple-code.md"
VERSION = "contracts 2"          # part of every cache key: a changed prompt asks again
CONTEXT_LIMIT = 60000
CALL = re.compile(r'(?<![\w$])([A-Za-z_$][\w$]*)\s*\(')
SCHEMA = {
    "type": "object",
    "properties": {"findings": {"type": "array", "items": {
        "type": "object",
        "properties": {"line": {"type": "integer"}, "function": {"type": "string"}, "guard": {"type": "string"},
                       "contract": {"type": "string"}, "fix": {"type": "string"}},
        "required": ["line", "function", "guard", "contract", "fix"]}}},
    "required": ["findings"],
}
PROMPT = """You check one file for one rule: code never guards against what the code it calls already rules out.

A guard is any code written for a case: a null or empty check, a size check, a loop over pages, a retry, a
fallback, a deduplication, a second lookup, a type check, a cross-check of a field the callee already filtered on,
a "just in case" branch. The contract is what the callee promises: its types, its documentation, its
specification, its body. Below are the contracts this file's calls lead to: the OpenAPI specification's
descriptions of the schemas and operations it names, and the doc comments and bodies of the functions it calls
elsewhere in the repository. When they leave a case open, read further with Read, Grep and Glob: the
specification, the callee, the generated client.

Follow a contract to its consequences. When it bounds a result (a unique key: at most one row; a non-null
return; a sorted list; a closed set of values), every guard for what lies outside the bound is a finding: paging
and its page limit, cursor checks, a "more than a page" check, deduplication, a re-check of a field the request
already filtered on, a null check of what can't be null.

Report a guard only when you can quote the contract that rules its case out, and say where the quote is. A case
the contract leaves open is not a finding. Not style, not naming, not formatting. A test that asserts what the
contract promises is not a finding; a test that sets up or checks a case the contract rules out is.

For each finding: the line in this file, the function, the guard (what the code checks, in a few words), the
contract (the quote and its file), and the fix: the simpler code, in a sentence or two. No findings: an empty list.

=== The file: {path} ===
{numbered}

=== The contracts its calls lead to ===
{context}
"""


def read(path):
    try:
        return open(path, encoding='utf-8').read()
    except (OSError, UnicodeDecodeError):
        return ''


# ---- The first layer: the compilers' and linters' own rules -------------------------------------------------

def settings_findings(tracked):
    """Each language present in the repository has its redundant-condition rule on, as an error."""
    def has(*exts):
        return any(f.endswith(exts) for f in tracked)

    def grep(names, pattern):
        rx = re.compile(pattern)
        return any(rx.search(read(f)) for f in tracked if os.path.basename(f) in names or f.endswith(tuple(n for n in names if n.startswith('.'))))

    out = []
    if has('.ts', '.tsx') and 'package.json' in tracked:
        eslint = ('eslint.config.js', 'eslint.config.mjs', 'eslint.config.cjs', 'eslint.config.ts', '.eslintrc',
                  '.eslintrc.json', '.eslintrc.js', '.eslintrc.cjs', '.eslintrc.yml', '.eslintrc.yaml')
        if not grep(eslint, r'no-unnecessary-condition[\'"]?\s*:\s*\[?\s*[\'"]?(error|2)\b'):
            out.append("TypeScript: ESLint's @typescript-eslint/no-unnecessary-condition isn't on as an error. Fix: add "
                       "'@typescript-eslint/no-unnecessary-condition': 'error' to the ESLint config (it needs typed linting).")
    if has('.kt', '.kts') and any(f.endswith(('.gradle.kts', '.gradle')) for f in tracked):
        if not grep(('.gradle.kts', '.gradle', 'gradle.properties'), r'allWarningsAsErrors\s*(=|\.set\()\s*true'):
            out.append("Kotlin: warnings aren't errors, so a senseless null check or a useless elvis compiles. Fix: "
                       "kotlin { compilerOptions { allWarningsAsErrors.set(true) } } in the build.")
    if has('.swift') and any(f.endswith(('project.pbxproj', 'project.yml', 'Package.swift')) for f in tracked):
        if not grep(('project.pbxproj', 'project.yml', 'Package.swift'),
                    r'SWIFT_TREAT_WARNINGS_AS_ERRORS\s*[:=]\s*"?(YES|true)|-warnings-as-errors|treatAllWarnings\(as: \.error\)'):
            out.append("Swift: warnings aren't errors, so comparing a non-optional to nil compiles. Fix: "
                       "SWIFT_TREAT_WARNINGS_AS_ERRORS = YES in the project's build settings.")
    if has('.java') and any(os.path.basename(f) in ('pom.xml', 'build.gradle', 'build.gradle.kts') for f in tracked):
        builds = ('pom.xml', 'build.gradle', 'build.gradle.kts')
        missing = [name for name, rx in (('Error Prone', r'(?i)error_?prone'), ('NullAway', r'NullAway'),
                                         ('-Werror', r'-Werror|<failOnWarning>\s*true'))
                   if not grep(builds, rx)]
        if missing:
            out.append(f"Java: {', '.join(missing)} missing from the build, so nullness isn't part of the types and a "
                       "redundant check can't be seen. Fix: the Error Prone compiler plugin with NullAway "
                       "(-XepOpt:NullAway:AnnotatedPackages=<your package>) and -Werror.")
    return out


# ---- The second layer: the contracts a file's calls lead to ---------------------------------------------------

def openapi_index(tracked):
    """Named blocks of every OpenAPI or Swagger specification in the repository: schema name -> text, and
    operationId -> the operation's text."""
    schemas, operations = {}, {}
    for f in tracked:
        if not f.endswith(('.yaml', '.yml', '.json')):
            continue
        text = read(f)
        head = text[:3000]
        if not re.search(r'(?m)^\s*["\']?(openapi|swagger)["\']?\s*:', head):
            continue
        if f.endswith('.json'):
            try:
                doc = json.loads(text)
            except ValueError:
                continue
            for name, block in {**doc.get('definitions', {}), **doc.get('components', {}).get('schemas', {})}.items():
                schemas.setdefault(name, []).append(f"{f}, schema {name}:\n{json.dumps(block, indent=1)[:6000]}")
            for path, ops in doc.get('paths', {}).items():
                for method, op in (ops.items() if isinstance(ops, dict) else []):
                    if isinstance(op, dict) and op.get('operationId'):
                        operations.setdefault(op['operationId'], []).append(f"{f}, {method.upper()} {path}:\n{json.dumps(op, indent=1)[:6000]}")
            continue
        lines = text.split('\n')
        indent = lambda ln: len(ln) - len(ln.lstrip(' '))  # noqa: E731
        block = lambda i: '\n'.join([lines[i]] + [ln for ln in _children(lines, i, indent)])[:6000]  # noqa: E731
        for i, ln in enumerate(lines):
            m = re.match(r'^(\s*)(schemas|definitions):\s*$', ln)
            if m:
                child = None
                for j in range(i + 1, len(lines)):
                    if not lines[j].strip() or lines[j].lstrip().startswith('#'):
                        continue
                    if indent(lines[j]) <= len(m.group(1)):
                        break
                    child = child if child is not None else indent(lines[j])
                    k = re.match(r'^\s*["\']?([\w.-]+)["\']?:\s*$', lines[j])
                    if indent(lines[j]) == child and k:
                        schemas.setdefault(k.group(1), []).append(f"{f}, schema {k.group(1)}:\n{block(j)}")
            o = re.match(r'^(\s*)operationId:\s*["\']?([\w.-]+)', ln)
            if o:
                j = i - 1
                while j >= 0 and (not lines[j].strip() or indent(lines[j]) >= len(o.group(1))):
                    j -= 1
                if j >= 0:
                    operations.setdefault(o.group(2), []).append(f"{f}, operation {o.group(2)}:\n{block(j)}")
    return schemas, operations


def _children(lines, i, indent):
    base = indent(lines[i])
    for ln in lines[i + 1:]:
        if ln.strip() and indent(ln) <= base:
            return
        yield ln


def function_index(code_files):
    """Every function in the repository's code: name -> [(path, doc and source)]."""
    index = {}
    for path in code_files:
        lang = code_scan.LANG.get(os.path.splitext(path)[1])
        text = read(path) if lang else ''
        if not text:
            continue
        raw = text.split('\n')
        for f in code_scan.functions(text, lang):
            doc_from = f.line - 1
            while doc_from > 0 and re.match(r'\s*(//|/\*|\*|#|@)', raw[doc_from - 1]):
                doc_from -= 1
            src = '\n'.join(raw[doc_from:min(f.end, f.line + 60)])
            index.setdefault(f.name, []).append((path, f"{path}:{f.line}, {f.name}:\n{src}"))
    return index


def context_for(path, text, lang, schemas, operations, functions):
    stripped = code_scan.strip(text, lang)
    words = set(re.findall(r'[A-Za-z_$][\w$]*', stripped))
    parts = [b for name in sorted(words & set(schemas)) for b in schemas[name]]
    parts += [b for name in sorted(words & set(operations)) for b in operations[name]]
    own = {f.name for f in code_scan.functions(text, lang)}
    calls = {}
    for m in CALL.finditer(stripped):
        name = m.group(1)
        if name not in code_scan.KEYWORDS and name not in own:
            calls[name] = calls.get(name, 0) + 1
    for name in sorted(calls, key=lambda n: -calls[n]):
        defs = [src for where, src in functions.get(name, []) if where != path]
        if 0 < len(defs) <= 3:
            parts += defs
    out, size = [], 0
    for p in parts:
        if size + len(p) > CONTEXT_LIMIT:
            out.append(f"(more contracts left out: the context's limit is {CONTEXT_LIMIT} characters; read further with the tools)")
            break
        out.append(p)
        size += len(p)
    return '\n\n'.join(out) or '(none found in the repository: read further with the tools if a call needs it)'


def ask(prompt, model, timeout):
    """The model's findings, or an error string. The child's own hooks are told who it is, so the practices hook
    inside it doesn't call this check again."""
    cmd = ['claude', '-p', '--output-format', 'json', '--json-schema', json.dumps(SCHEMA),
           '--tools', 'Read,Grep,Glob', '--allowedTools', 'Read,Grep,Glob', '--no-session-persistence']
    if model:
        cmd += ['--model', model]
    env = dict(os.environ, PRACTICES_CONTRACTS_CHILD='1')
    try:
        run = subprocess.run(cmd, input=prompt, capture_output=True, text=True, timeout=timeout, env=env)
    except subprocess.TimeoutExpired:
        return None, f"the model didn't answer within {timeout} s (CONTRACTS_TIMEOUT)"
    except OSError as e:
        return None, f"the claude CLI couldn't run: {e}"
    if run.returncode != 0:
        return None, f"the claude CLI failed ({run.returncode}): {(run.stderr or run.stdout).strip()[:300]}"
    try:
        out = json.loads(run.stdout)
        if out.get('is_error'):
            return None, f"the model answered with an error: {str(out.get('result'))[:300]}"
        data = out.get('structured_output')
        if data is None:
            data = json.loads(out.get('result') or '{}')
        return [f for f in data.get('findings', []) if isinstance(f, dict)], None
    except (ValueError, AttributeError) as e:
        return None, f"the model's answer isn't the findings' JSON ({e}): {run.stdout[:200]}"


def audit(path, schemas, operations, functions, cache, model, timeout):
    lang = code_scan.LANG.get(os.path.splitext(path)[1])
    text = read(path)
    if not lang or not text.strip():
        return path, [], None
    context = context_for(path, text, lang, schemas, operations, functions)
    numbered = '\n'.join(f"{i + 1:5} {ln}" for i, ln in enumerate(text.split('\n')))
    prompt = PROMPT.replace('{path}', path).replace('{numbered}', numbered).replace('{context}', context)
    key = hashlib.sha256('\0'.join((VERSION, model, path, prompt)).encode()).hexdigest()
    hit = os.path.join(cache, key + '.json')
    if os.path.isfile(hit):
        try:
            return path, json.load(open(hit, encoding='utf-8')), None
        except ValueError:
            pass
    found, err = ask(prompt, model, timeout)
    if err:
        return path, None, err
    os.makedirs(cache, exist_ok=True)
    with open(hit, 'w', encoding='utf-8') as f:
        json.dump(found, f)
    return path, found, None


MARK = re.compile(r'practices-allow contracts:\s*(.*?)\s*(\*/|-->|$)')


def unmarked(path, items):
    """The findings outside a function marked `practices-allow contracts: <reason>` (on its line or the three
    above, the reason three words or more)."""
    text = read(path)
    raw = text.split('\n')
    marked = []
    for f in code_scan.functions(text, code_scan.LANG[os.path.splitext(path)[1]]):
        for ln in range(max(1, f.line - 3), f.line + 1):
            m = MARK.search(raw[ln - 1])
            if m and len(m.group(1).split()) >= 3:
                marked.append((f.line, f.end))
    return [i for i in items if not any(a <= int(i.get('line') or 0) <= b for a, b in marked)]


def main(argv):
    opts = {'--files': '', '--all': '', '--baseline': '', '--cache': ''}
    flags = set()
    while argv:
        a = argv.pop(0)
        if a in opts:
            opts[a] = argv.pop(0) if argv else ''
        elif a in ('--whole', '--write-baseline', '--settings-only'):
            flags.add(a)
        else:
            print(f"contracts-audit.py: unknown argument {a}", file=sys.stderr)
            return 2
    lst = lambda p: [x for x in read(p).split('\n') if x] if p else []  # noqa: E731
    files, tracked = lst(opts['--files']), lst(opts['--all'])
    settings = settings_findings(tracked)
    found, errors = {}, []
    if '--settings-only' not in flags and files:
        if not shutil.which('claude'):
            errors.append("the claude CLI isn't installed, so the contracts are unread: install Claude Code (the check fails closed).")
        else:
            schemas, operations = openapi_index(tracked)
            code = [f for f in tracked if code_scan.LANG.get(os.path.splitext(f)[1])]
            functions = function_index(code)
            model = os.environ.get('CONTRACTS_MODEL', '')
            timeout = int(os.environ.get('CONTRACTS_TIMEOUT') or 300)
            jobs = max(1, int(os.environ.get('CONTRACTS_JOBS') or 4))
            with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
                for path, items, err in pool.map(lambda p: audit(p, schemas, operations, functions, opts['--cache'], model, timeout), files):
                    if err:
                        errors.append(f"{path}: {err}")
                    elif items:
                        items = unmarked(path, items)
                    if items:
                        found[path] = [f"{path}:{i.get('line')} {i.get('function')}: guards {i.get('guard')}, which the contract "
                                       f"rules out ({i.get('contract')}). Fix: {i.get('fix')}" for i in items]
    baseline = opts['--baseline']
    if '--write-baseline' in flags:
        if errors:
            print("check-contracts: no baseline written, as some files couldn't be read:")
            for e in errors:
                print(f"  - {e}")
            return 2
        with open(baseline, 'w', encoding='utf-8') as out:
            out.write("# Guards the contracts already rule out, per file (common/simple-code.md): \"path count\".\n"
                      "# check-contracts fails when a count rises, and when it falls until it is lowered here.\n"
                      "# Written by check-contracts --write-baseline; at zero, delete the file.\n")
            for k in sorted(found):
                out.write(f"{k} {len(found[k])}\n")
        print(f"check-contracts: wrote {baseline}, {sum(map(len, found.values()))} findings in {len(found)} files.")
        return 0
    allowed = {}
    if baseline and os.path.isfile(baseline):
        for line in read(baseline).split('\n'):
            parts = line.split()
            if len(parts) >= 2 and not parts[0].startswith('#') and parts[-1].isdigit():
                allowed[' '.join(parts[:-1])] = int(parts[-1])
    findings, ratchet = list(settings), []
    for path in sorted(set(found) | (set(allowed) & set(files))):
        have, may = len(found.get(path, [])), allowed.get(path)
        if may is None:
            findings += found[path]
        elif have > may:
            ratchet.append(f"{path}: {have} findings, more than the {may} {baseline} allows: fix the new ones (below).")
            findings += found[path]
        elif have < may:
            ratchet.append(f"{path}: down to {have}: lower its number in {baseline} to {have}" + (", or remove its line." if have == 0 else "."))
    if errors:
        print("check-contracts could not read the contracts of these, so it can't say they are clean (it fails closed):")
        for e in errors:
            print(f"  - {e}")
    total = len(findings) + len(ratchet)
    if total:
        print(f"\n[contracts] {total} finding{'s' if total > 1 else ''}. Rule: {RULE} ({DOC}).")
        print("  Fix: delete the guard and write the simple code the contract allows; a case the contract leaves open stays.")
        print("  A deliberate exception: mark the function's line or one of the three above, practices-allow contracts: <the reason>.")
        for line in ratchet + findings:
            print(f"  - {line}")
    asked = '' if '--settings-only' in flags else f"{len(files)} code files asked about, "
    print(f"\ncheck-contracts: {asked}{total or 'no'} finding{'s' if total != 1 else ''}.")
    return 2 if errors else 1 if total else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
