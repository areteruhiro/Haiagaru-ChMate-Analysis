#!/usr/bin/env python3
"""Build public analysis indexes from a checked-out Haiagaru-Morphe tree and symbol exports."""
from __future__ import annotations
import argparse
import csv
import gzip
import json
import re
import shutil
import subprocess
from pathlib import Path
from urllib.parse import quote

VERSIONS = ('191', '242')
SOURCE_URL = 'https://github.com/areteruhiro/Haiagaru-Morphe'
BINDINGS = Path('patches/src/main/resources/chmate/class-bindings')
PATCH_DIR = 'patches/src/main/kotlin/app/morphe/patches/chmate'
PROFILE = Path(PATCH_DIR) / 'HaiagaruPatch.kt'


def git(source: Path, *args: str) -> str:
    return subprocess.check_output(['git', '-C', str(source), *args], encoding='utf-8')


def files(source: Path, *prefixes: str) -> list[Path]:
    return [Path(p) for p in git(source, 'ls-files', '-z', '--', *prefixes).split('\0') if p]


def read(source: Path, path: Path) -> str:
    return (source / path).read_text(encoding='utf-8-sig', errors='replace')


def write_tsv(path: Path, header: list[str], rows) -> None:
    with path.open('w', encoding='utf-8', newline='') as out:
        writer = csv.writer(out, delimiter='\t', lineterminator='\n')
        writer.writerow(header)
        writer.writerows(rows)


def binding_sections(text: str) -> dict[str, list[str]]:
    groups: dict[str, list[str]] = {}
    for line in text.splitlines():
        if line.startswith('[') and line.endswith(']'):
            group = line[1:-1]
            groups[group] = []
        elif line.startswith('L') and line.endswith(';'):
            groups[group].append(line)
    return groups


def catalog_classes(output: Path, version: str) -> set[str]:
    with gzip.open(output / version / 'classes.tsv.gz', 'rt', encoding='utf-8', newline='') as stream:
        return {row['class'] for row in csv.DictReader(stream, delimiter='\t')}


def source_link(commit: str, path: str, line: int | None = None) -> str:
    suffix = f'#L{line}' if line else ''
    return f'{SOURCE_URL}/blob/{commit}/{quote(path, safe="/")}{suffix}'


def public_note(text: str) -> str:
    # Keep the research findings while making workstation-specific paths portable.
    text = re.sub(r'(?i)(?:[A-Z]:[\\/]Users[\\/][^\\/\s`"<>]+)', '<LOCAL_HOME>', text)
    return re.sub(r'\bd5497008\b', '<DEVICE_SERIAL>', text)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    options = parser.parse_args()
    source, output = options.source.resolve(), options.output.resolve()
    commit = git(source, 'rev-parse', 'HEAD').strip()
    known = {v: catalog_classes(output, v) for v in VERSIONS}
    groups: dict[str, dict[str, list[str]]] = {}
    all_symbols: list[tuple] = []
    patch_functions: list[tuple] = []
    operation_sites: dict[str, list[tuple]] = {}
    descriptor = re.compile(r'L[A-Za-z0-9_$/]+;')
    binary_name = re.compile(r'\b(?:o|jp\.syoboi\.a2chMate)\.[A-Za-z0-9_$]+(?:\.[A-Za-z0-9_$]+)*')
    function = re.compile(r'^\s*(?:(?:private|internal|public|protected|inline|override|suspend|operator|static|final|open)\s+)*fun\s+(.+?)\s*\(')
    operation = re.compile(r'boundClassForEach\("([^"\r\n]+)"\)')
    inputs = files(source, PATCH_DIR, 'extensions/chmate/src/main/java', 'extensions/chmate/src/main/kotlin', 'scripts')
    for path in inputs:
        if path.suffix not in {'.kt', '.java', '.js', '.py'}:
            continue
        for line_no, line in enumerate(read(source, path).splitlines(), 1):
            normalized = line.replace("${'$'}", '$').replace('\\$', '$')
            references = set(descriptor.findall(normalized))
            for name in binary_name.findall(normalized):
                candidate = 'L' + name.replace('.', '/') + ';'
                if any(candidate in known[v] for v in VERSIONS):
                    references.add(candidate)
            for symbol in sorted(references):
                present = [v for v in VERSIONS if symbol in known[v]]
                if present:
                    all_symbols.append((symbol, ','.join(present), path.as_posix(), line_no, source_link(commit, path.as_posix(), line_no)))
            if path.suffix == '.kt' and path.as_posix().startswith(PATCH_DIR):
                match = function.match(line)
                if match:
                    patch_functions.append((path.as_posix(), line_no, match.group(1), source_link(commit, path.as_posix(), line_no)))
                for match in operation.finditer(line):
                    operation_sites.setdefault(match.group(1), []).append((path.as_posix(), line_no))
    headers = ['descriptor', 'present_in_stock', 'source_file', 'line', 'source_url']
    write_tsv(output / 'common/source-symbols.tsv', headers, sorted(all_symbols))
    write_tsv(output / 'common/patch-functions.tsv', ['source_file', 'line', 'function', 'source_url'], patch_functions)
    for version in VERSIONS:
        target = output / version
        text = read(source, BINDINGS / f'{version}.txt')
        (target / 'class-bindings.txt').write_text(text, encoding='utf-8', newline='\n')
        groups[version] = binding_sections(text)
        rows = []
        for operation_name, symbols in groups[version].items():
            for symbol in symbols:
                sites = operation_sites.get(operation_name, [])
                links = ','.join(source_link(commit, p, n) for p, n in sites)
                rows.append((operation_name, symbol, str(symbol in known[version]).lower(), links))
        write_tsv(target / 'patch-bindings.tsv', ['operation', 'descriptor', 'present_in_stock', 'source_urls'], rows)
        write_tsv(target / 'source-symbols.tsv', headers, (row for row in all_symbols if version in row[1].split(',')))
    operations = sorted(set(groups['191']) | set(groups['242']))
    write_tsv(output / 'common/binding-operations.tsv', ['operation', 'owners_191', 'owners_242', 'shared_descriptors', 'source_urls'], (
        (name, len(groups['191'].get(name, [])), len(groups['242'].get(name, [])),
         len(set(groups['191'].get(name, [])) & set(groups['242'].get(name, []))),
         ','.join(source_link(commit, p, n) for p, n in operation_sites.get(name, []))) for name in operations))
    profile_lines = read(source, PROFILE).splitlines()
    profiles: dict[str, dict[str, tuple[str, int]]] = {}
    for version in VERSIONS:
        start = next(i for i, line in enumerate(profile_lines) if f'"0.8.10.{version} dev" -> ChMateProfile(' in line)
        assignments = {}
        for index in range(start + 1, len(profile_lines)):
            line = profile_lines[index]
            if line.strip() == ')':
                break
            match = re.match(r'\s*(\w+)\s*=\s*(.*),\s*$', line)
            if match:
                value = match.group(2).replace("${'$'}", '$').replace('\\$', '$').strip('"')
                assignments[match.group(1)] = (value, index + 1)
        profiles[version] = assignments
        write_tsv(output / version / 'profile.tsv', ['property', 'value', 'source_url'],
                  ((key, value, source_link(commit, PROFILE.as_posix(), line)) for key, (value, line) in assignments.items()))
    write_tsv(output / 'common/profile-comparison.tsv', ['property', '191', '242', '191_source', '242_source'], (
        (key, profiles['191'].get(key, ('', 0))[0], profiles['242'].get(key, ('', 0))[0],
         source_link(commit, PROFILE.as_posix(), profiles['191'][key][1]) if key in profiles['191'] else '',
         source_link(commit, PROFILE.as_posix(), profiles['242'][key][1]) if key in profiles['242'] else '')
        for key in sorted(set(profiles['191']) | set(profiles['242']))))
    notes = files(source, 'docs')
    index = ['# 過去の解析・検証資料', '', 'Haiagaru開発リポジトリに記録された資料のスナップショットです。日付・記載対象版・検証条件は各資料に従ってください。', '', '| 資料 | 記載版 | 元資料 |', '|---|---|---|']
    for path in notes:
        text = read(source, path)
        relative = path.relative_to('docs')
        destination = output / 'research' / 'notes' / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(public_note(text), encoding='utf-8', newline='\n')
        title = next((line.lstrip('# ').strip() for line in text.splitlines() if line.startswith('#') and line.lstrip('# ').strip()), path.stem)
        title = title.replace('|', '\\|')[:160]
        versions = ' / '.join(v for v in VERSIONS if re.search(r'(?<!\d)' + v + r'(?!\d)', text)) or '共通・その他'
        index.append(f'| [{title}](notes/{quote(relative.as_posix(), safe="/")}) | {versions} | [元資料]({source_link(commit, path.as_posix())}) |')
    (output / 'research' / 'README.md').write_text('\n'.join(index) + '\n', encoding='utf-8')
    scripts = files(source, 'scripts')
    write_tsv(output / 'common/verification-tools.tsv', ['source_file', 'source_url'],
              ((p.as_posix(), source_link(commit, p.as_posix())) for p in scripts))
    (output / 'common/source.json').write_text(json.dumps({'repository': SOURCE_URL, 'commit': commit,
        'docs': len(notes), 'source_symbol_references': len(all_symbols), 'patch_functions': len(patch_functions),
        'bindings': {v: {'operations': len(groups[v]), 'owner_references': sum(map(len, groups[v].values()))} for v in VERSIONS},
        'verification_tools': len(scripts)}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'Indexed {len(notes)} research files, {len(all_symbols)} source references, {len(scripts)} tools')


if __name__ == '__main__':
    main()