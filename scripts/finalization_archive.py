"""Lossless, no-overwrite archival and exact task/journal location resolution."""
from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator, Mapping
from contextlib import contextmanager, nullcontext
from dataclasses import dataclass
import errno
import os
from pathlib import Path
import re
from urllib.parse import quote, unquote, urlsplit

from atomic_filesystem import rename_no_replace
from finalization_evidence import ancestor, commit, git, git_blob
from finalization_support import Refusal, atomic_write, digest, encoded, field, fsync_dir, manifest, normalized_state, read_json, require, safe_path, section, text
from finalization_knowledge import integrity as knowledge_integrity
from finalization_outputs import integrity as outputs_integrity


IDENTITY_LEDGER_HEADING = '### Exact Identity' + ' Match Ledger'
# Current files whose links follow an archived task or specification.
LINK_FILES = ('.ai/memory/state.md', '.ai/memory/architecture.md', '.ai/specs/README.md',
              '.ai/specs/00-remaining-scope-index.md', '.ai/README.md')
PHASE_HANDOFF_SLUG = 'model-only-harnesses-and-rule-naming'
PHASE_HANDOFF = (
    '- Phase 2 names, content splits, final semantics records, finalization-journal relocation and '
    'integrated verification [source: specification phase boundary]. '
    'Phase 2 begins after owner integration of the validated Phase 1 stack.'
)


def identity(root: Path, original_task: Path) -> str:
    return digest((str(root) + '\0' + original_task.relative_to(root).as_posix()).encode())


def journal_path(root: Path, stable_id: str) -> Path:
    return root / '.ai/context/finalization' / stable_id / 'journal.json'


def validate_journal(root: Path, path: Path) -> dict:
    document = read_json(path)
    validate_journal_document(root, path, document)
    return document


def validate_journal_document(root: Path, path: Path, document: dict) -> None:
    require(document.get('schema_version') == 1 and document.get('project_root') == str(root), 'journal-invalid', 'Journal schema or project identity differs')
    original = safe_path(Path(document.get('task_original', '')), root)
    stable_id = identity(root, original)
    require(document.get('id') == stable_id and path == journal_path(root, stable_id), 'journal-invalid', 'Journal filename does not match original task identity')
    require(original.parent == root / '.ai/tasks/todo', 'journal-invalid', 'Original task is not directly under tasks/todo')
    for key in ('task_current', 'spec_original', 'spec_current', 'snapshot_path'):
        require(isinstance(document.get(key), str), 'journal-invalid', 'Journal path is missing: ' + key)
        safe_path(Path(document[key]), root)
    require(Path(document['task_current']) in {original, root / '.ai/tasks/completed' / original.name}, 'journal-invalid', 'Invalid current task location')
    require(isinstance(document.get('repositories'), list) and isinstance(document.get('actions'), list), 'journal-invalid', 'Journal plan is missing')
    authorization = document.get('authorization')
    expected = {'invocation': 'phase-finalize', 'task_path': str(original), 'cleanup': True}
    require(authorization == expected and authorization['cleanup'] is True,
            'authorization-required', 'Journal authorization differs from the original task binding')


def journal_files(root: Path) -> Iterator[Path]:
    directory = safe_path(root / '.ai/context/finalization', root)
    if directory.exists():
        for path in sorted(directory.glob('*/journal.json')):
            yield safe_path(path, root)


def all_journals(root: Path) -> list[tuple[Path, dict]]:
    return [(path, validate_journal(root, path)) for path in journal_files(root)]


def resolve(root: Path, selected: Path) -> tuple[Path, Path, Path, dict | None]:
    selected = safe_path(selected if selected.is_absolute() else root / selected, root)
    journals = all_journals(root)
    matched = [(path, document) for path, document in journals if str(selected) in {
        document['task_original'], document['task_current'], document['spec_original'], document['spec_current']}]
    is_spec = selected.parent in {root / '.ai/specs', root / '.ai/specs/completed'}
    if not is_spec:
        require(selected.parent in {root / '.ai/tasks/todo', root / '.ai/tasks/completed'}, 'task-invalid', 'Target must be one task directory or spec path')
    if is_spec:
        tasks: list[Path] = []
        for parent in (root / '.ai/tasks/todo', root / '.ai/tasks/completed'):
            safe_path(parent, root)
            for state in sorted(parent.glob('*/state.md')):
                safe_path(state, root)
                pointer = field(text(state), 'spec_path', top=True)
                if pointer and safe_path(root / pointer, root) == selected:
                    tasks.append(state.parent)
        for _, document in matched:
            task = Path(document['task_current'])
            moved = root / '.ai/tasks/completed' / Path(document['task_original']).name
            if not task.exists() and moved.exists() and document.get('archive_intent'):
                task = moved
            if task not in tasks:
                tasks.append(task)
        require(tasks, 'task-not-found', 'No task records this exact spec path')
        require(len(tasks) == 1, 'task-ambiguous', 'Several tasks record this spec; provide an exact task directory')
        task = tasks[0]
        matched = [(path, document) for path, document in journals if str(task) in {document['task_original'], document['task_current']}
                   or (document.get('archive_intent') and task == root / '.ai/tasks/completed' / Path(document['task_original']).name)]
    else:
        task = selected
    require(len(matched) <= 1, 'journal-ambiguous', 'Multiple journals claim the selected task')
    if matched:
        path, document = matched[0]
        task = Path(document['task_current'])
        moved = root / '.ai/tasks/completed' / Path(document['task_original']).name
        if not task.exists() and moved.exists() and document.get('archive_intent'):
            task = moved
        spec = Path(document['spec_current'])
        moved_spec = root / '.ai/specs/completed' / Path(document['spec_original']).name
        if not spec.exists() and moved_spec.exists() and document.get('archive_intent', {}).get('move_spec'):
            spec = moved_spec
        require(task.is_dir() and spec.is_file(), 'archive-recovery-incomplete', 'Neither recorded nor planned archive locations are available')
        return task, spec, path, document
    require(task.is_dir(), 'task-not-found', 'Task directory does not exist and no journal resolves its original path')
    pointer = field(text(task / 'state.md'), 'spec_path', top=True)
    require(pointer, 'spec-not-recorded', 'Task does not record spec_path')
    spec = safe_path(root / pointer, root)
    require(spec.parent in {root / '.ai/specs', root / '.ai/specs/completed'} and spec.is_file(), 'spec-not-found', 'Recorded spec path is unavailable')
    original_task = root / '.ai/tasks/todo' / task.name
    path = journal_path(root, identity(root, original_task))
    return task, spec, path, None


def copy_snapshot(source: Path, destination: Path, root: Path) -> None:
    safe_path(destination, root)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        require(destination.read_bytes() == source.read_bytes(), 'snapshot-conflict', 'Existing recovery snapshot differs')
        return
    with destination.open('xb') as handle:
        handle.write(source.read_bytes())
        handle.flush()
        os.fsync(handle.fileno())
    fsync_dir(destination.parent)


def snapshot(root: Path, task: Path, spec: Path, directory: Path) -> dict:
    task_files = manifest(task)
    for name in task_files:
        copy_snapshot(task / name, directory / 'task' / name, root)
    copy_snapshot(spec, directory / 'spec.md', root)
    # Record empty directories as well as files; rename preserves the complete tree.
    task_directories = [p.relative_to(task).as_posix() for p in sorted(task.rglob('*')) if p.is_dir()]
    for name in task_directories:
        (directory / 'task' / name).mkdir(parents=True, exist_ok=True)
    return {'task_files': task_files, 'task_directories': task_directories, 'spec_sha256': digest(spec.read_bytes())}


def integrity(root: Path, task: Path, spec: Path, journal: dict, *, indexes: bool = True,
              current_knowledge: bool = True) -> None:
    knowledge_integrity(root, journal, indexes=indexes, current=current_knowledge)
    outputs_integrity(root, journal)
    recovery = safe_path(Path(journal['snapshot_path']), root)
    original = journal['manifest']['task_files']
    actual = manifest(task)
    require(set(actual) == set(original), 'protected-content-changed', 'Original task file inventory changed')
    directories = [p.relative_to(task).as_posix() for p in sorted(task.rglob('*')) if p.is_dir()]
    require(directories == journal['manifest'].get('task_directories', []), 'protected-content-changed', 'Original task directory inventory changed')
    for name, sha in original.items():
        saved = recovery / 'task' / name
        require(saved.is_file() and digest(saved.read_bytes()) == sha, 'snapshot-conflict', 'Original task recovery snapshot changed')
        if name == 'state.md':
            require(digest(normalized_state(text(task / name))) == journal['original_state_sha256'], 'protected-content-changed', 'Original state audit or protected fields changed')
        else:
            plans = [plan for plan in journal.get('archive_intent', {}).get('moving_links', []) if plan['kind'] == 'task' and plan['name'] == name]
            allowed = {sha, *(plan['after_sha256'] for plan in plans)}
            require(actual[name] in allowed, 'protected-content-changed', f'Original task file changed: {name}')
    allowed_spec = {journal['manifest']['spec_sha256'], *(plan['after_sha256'] for plan in journal.get('archive_intent', {}).get('moving_links', []) if plan['kind'] == 'spec')}
    require(digest(spec.read_bytes()) in allowed_spec
            and digest((recovery / 'spec.md').read_bytes()) == journal['manifest']['spec_sha256'],
            'requirements-changed', 'Original specification requirements or recovery snapshot changed')


def move_no_replace(source: Path, destination: Path, root: Path) -> None:
    """Archive atomically while refusing any existing destination."""
    safe_path(source, root)
    safe_path(destination, root)
    require(source.stat().st_dev == destination.parent.stat().st_dev, 'archive-cross-device', 'Archive must remain on the same filesystem')
    try:
        rename_no_replace(source, destination)
    except OSError as error:
        code = error.errno
        check = 'archive-collision' if code in (errno.EEXIST, errno.ENOTEMPTY) else 'archive-cross-device' if code == errno.EXDEV else 'archive-unavailable'
        raise Refusal(check, f'No-overwrite rename failed: {error.strerror}') from None
    fsync_dir(source.parent)
    fsync_dir(destination.parent)


class PinnedTree:
    """The files of one commit, under the paths that they have in a checkout."""

    def __init__(self, root: Path, revision: str) -> None:
        self.root, self.revision = root, revision
        rows = (row.split('\t', 1) for row in git(root, 'ls-tree', '-r', '-z', revision).split('\0') if row)
        self.files = {name: tuple(metadata.split()) for metadata, name in rows}

    def below(self, path: Path) -> dict[str, tuple[str, ...]]:
        """The entries of a file or of a directory."""
        name = path.relative_to(self.root).as_posix()
        return {other: entry for other, entry in self.files.items() if other == name or other.startswith(name + '/')}

    def read(self, name: str) -> bytes | None:
        if name not in self.files:
            return None
        mode, _, identity = self.files[name]
        require(mode in {'100644', '100755'}, 'unsafe-path', f'{name} is not a regular file at {self.revision}')
        return git_blob(self.root, identity)

    def states(self) -> Iterator[Path]:
        for parent in ('todo', 'completed'):
            yield from sorted(self.root / name for name in self.files
                              if re.fullmatch(rf'\.ai/tasks/{parent}/[^/]+/state\.md', name))


class PlannedCheckout:
    """What the archive step finds on disk: the files of the pinned tip and those that Git does not track."""

    def __init__(self, tip: PinnedTree, here: PinnedTree) -> None:
        self.root, self.tip, self.here = tip.root, tip, here

    def exists(self, path: Path) -> bool:
        safe_path(path, self.root)
        return bool(self.tip.below(path)) or path.exists() and not self.here.below(path)

    def text(self, path: Path) -> str:
        content = self.tip.read(path.relative_to(self.root).as_posix())
        try:
            return text(path) if content is None else content.decode()
        except UnicodeDecodeError as error:
            raise Refusal('input-unreadable', f'Cannot read {path}: {error}') from error

    def states(self) -> Iterator[Path]:
        found = {*self.tip.states(), *(path for path in recorded_states(self.root) if not self.here.below(path))}
        yield from sorted(found, key=lambda path: (path.parent.parent.name == 'completed', path))


def recorded_states(root: Path) -> Iterator[Path]:
    for parent in (root / '.ai/tasks/todo', root / '.ai/tasks/completed'):
        yield from sorted(parent.glob('*/state.md'))


@contextmanager
def naming(subject: object) -> Iterator[None]:
    """Begin the reason of a refusal with what it is about, such as a file."""
    try:
        yield
    except Refusal as error:
        raise Refusal(error.check, f'{subject}: {error.reason}') from error


def spec_eligible(root: Path, task: Path, spec: Path, journal: dict,
                  planned: PlannedCheckout | None = None) -> tuple[bool, str]:
    """Tell whether the specification is complete, from the tasks on disk or in a planned checkout."""
    phase_entries = [int(value) for value in re.findall(r'^#{2,3} Phase ([1-9][0-9]*)\b', text(spec), re.M)]
    phases = set(phase_entries)
    if len(phase_entries) != len(phases) or (phases and phases != set(range(1, max(phases) + 1))):
        return False, 'phase-manifest-ambiguous'
    count = field(text(task / 'state.md'), 'spec_phase_count', top=True)
    if count:
        require(count.isdigit() and int(count) > 0, 'spec-phase-invalid', 'Invalid recorded phase count')
        phases |= set(range(1, int(count) + 1))
    completed_phases: set[int] = set()
    original_spec = Path(journal['spec_original'])
    handoff_spec = (original_spec.parent == root / '.ai/specs' and original_spec.suffix == '.md'
                    and re.fullmatch(r'[0-9]+-' + PHASE_HANDOFF_SLUG, original_spec.stem) is not None)
    for state_path in planned.states() if planned else recorded_states(root):
        with naming(state_path) if planned else nullcontext():
            safe_path(state_path, root)
            state = planned.text(state_path) if planned else text(state_path)
            pointer = field(state, 'spec_path', top=True)
            if not pointer or safe_path(root / pointer, root) not in {spec, original_spec, root / '.ai/specs/completed' / original_spec.name}:
                continue
            active = field(state, 'active_phase', top=True)
            if state_path.parent != task and state_path.parent.parent.name != 'completed':
                return False, 'active-other-phases'
            if active:
                require(active.isdigit(), 'spec-phase-invalid', 'Invalid recorded active phase')
            phases_section = section(state, '## Phases')
            for marker in ('execution', 'validation'):
                recorded = re.findall(r'^- ' + marker + r':\s*(.*?)\s*$', phases_section, re.M)
                if recorded != ['complete']:
                    return False, 'phase-completion-unverified'
            if active:
                number = int(active)
                if number not in phases or number in completed_phases:
                    return False, 'phase-manifest-ambiguous'
                completed_phases.add(number)
            if re.search(r'^- (?:execution|validation): (?!complete\s*$)', state, re.M):
                return False, 'active-other-phases'
            plan_path = state_path.parent / 'plan.md'
            plan = ''
            if planned.exists(plan_path) if planned else plan_path.exists():
                plan = planned.text(plan_path) if planned else text(plan_path)
            if re.search(r'^\s*\|.*\|\s*(?:deferred|blocked|not-reached)\s*\|', plan, re.M):
                return False, 'unfinished-scope'
            preserved_handoff = (
                handoff_spec and phase_entries == [1, 2]
                and state_path.parent == root / '.ai/tasks/completed' / ('task-' + original_spec.stem + '-p1')
                and active == '1' and field(state, 'spec_phase_count', top=True) == '2'
                and task in {root / '.ai/tasks' / directory / ('task-' + original_spec.stem + '-p2')
                             for directory in ('todo', 'completed')}
                and section(state, '## Deferred').strip() == PHASE_HANDOFF
            )
            if (not preserved_handoff and section_nonempty(state, '## Deferred')) or section_nonempty(state, '## Outstanding Scope'):
                return False, 'unfinished-scope'
    if phases and not phases <= completed_phases:
        return False, 'active-other-phases'
    # Explicit outstanding requirements remain product scope, even with validation complete.
    for heading in ('## Deferred', '## Outstanding Scope'):
        content = section_nonempty(text(task / 'state.md'), heading)
        if content:
            return False, 'unfinished-scope'
    return True, 'complete'


def section_nonempty(value: str, heading: str) -> bool:
    from finalization_support import section
    body = section(value, heading).strip().casefold()
    legacy_empty = '(none) — no issue or required subtask scope deferred; optional hardening proposals retained separately.'
    if heading == '## Deferred' and body == legacy_empty:
        return False
    return body not in {'', 'none', '(none)', '- none', '- (none)'}


def identity_ledger_path(root: Path) -> str | None:
    directory = safe_path(root / '.ai/tasks/completed', root)
    return identity_ledger((path.relative_to(root).as_posix(), safe_path(path, root).read_bytes())
                           for path in sorted(directory.glob('*/state.md')))


def identity_ledger(states: Iterable[tuple[str, bytes]]) -> str | None:
    heading = IDENTITY_LEDGER_HEADING.encode()
    matches = [relative for relative, content in states if heading in content.splitlines()]
    require(len(matches) <= 1, 'identity-ledger-invalid', 'Several completed tasks contain the identity ledger')
    return matches[0] if matches else None


def relocate_identity_ledger(content: str, source: str, destination: str) -> str:
    lines = content.splitlines(keepends=True)
    headings = [index for index, line in enumerate(lines) if line.rstrip('\r\n') == IDENTITY_LEDGER_HEADING]
    require(len(headings) == 1, 'identity-ledger-invalid', 'Expected one exact identity ledger heading')
    start = headings[0] + 1
    stop = next((index for index in range(start, len(lines)) if lines[index].startswith('### ')), len(lines))
    row_prefix = re.compile(r'^\|[ \t]*`([^`]+)`[ \t]*\|')
    count = r'`[^`]+`[ \t]*×[ \t]*0*[1-9][0-9]*(?:[ \t]+per line)?'
    row_suffix = re.compile(rf'[ \t]*[0-9]+(?:,[ \t]*[0-9]+)*[ \t]*\|[ \t]*{count}'
                            rf'(?:[ \t]*;[ \t]*{count})*[ \t]*\|')
    matches = []
    for index in range(start, stop):
        line = lines[index]
        entry = row_prefix.match(line)
        if entry and entry[1] in {source, destination}:
            require(entry[1] == source and row_suffix.fullmatch(line[entry.end():].rstrip('\r\n')),
                    'identity-ledger-invalid', 'Invalid or competing specification identity locator')
            matches.append((index, *entry.span(1)))
        elif line.startswith('|') and (f'`{source}`' in line or f'`{destination}`' in line):
            raise Refusal('identity-ledger-invalid', 'Malformed specification identity locator')
    require(len(matches) <= 1, 'identity-ledger-invalid', 'Several identity ledger rows claim the specification')
    if matches:
        index, beginning, end = matches[0]
        lines[index] = lines[index][:beginning] + destination + lines[index][end:]
    return ''.join(lines)


@dataclass(frozen=True)
class Relocation:
    """The recorded move of a task and its specification, for files that are given as contents.

    Paths are relative to the repository. The specification stays in place when both of its paths
    are equal. `existing` names the files that links may lead to, at their old or new location.
    """

    task_source: str
    task_destination: str
    spec_source: str
    spec_destination: str
    existing: frozenset[str]

    def relocate(self, files: Mapping[str, bytes]) -> dict[str, bytes]:
        """Return the files with the links that the archive step writes. This reads nothing from disk."""
        root = Path('/repository')
        moves = [root / path for path in (self.task_source, self.task_destination,
                                          self.spec_source, self.spec_destination)]
        known = {root / path for path in self.existing}
        known |= {parent for path in known for parent in path.parents}
        ledger = None
        if self.spec_source != self.spec_destination:
            ledger = identity_ledger((path, content) for path, content in files.items()
                                     if re.fullmatch(r'\.ai/tasks/completed/[^/]+/state\.md', path))
        result = dict(files)
        for relative in files:
            if relative not in LINK_FILES and relative != ledger:
                continue
            try:
                value = files[relative].decode()
            except UnicodeDecodeError as error:
                raise Refusal('input-unreadable', f'{relative} is not UTF-8: {error}') from error
            if relative == ledger:
                value = relocate_identity_ledger(value, self.spec_source, self.spec_destination)
            else:
                value = relocated_document(root / relative, root / relative, value, root, *moves,
                                           current_index=True, exists=known.__contains__)
            result[relative] = value.encode()
        return result


def pointer_plans(root: Path, journal: dict, task_destination: Path, spec_destination: Path, move_spec: bool) -> list[dict]:
    result: list[dict] = []
    original_task = Path(journal['task_original'])
    original_spec = Path(journal['spec_original'])
    ledger = identity_ledger_path(root) if move_spec else None
    for relative in (*LINK_FILES, ledger) if ledger else LINK_FILES:
        path = safe_path(root / relative, root)
        if not path.exists():
            continue
        before = path.read_bytes()
        if relative == ledger:
            after = relocate_identity_ledger(before.decode(), original_spec.relative_to(root).as_posix(),
                                             spec_destination.relative_to(root).as_posix()).encode()
        else:
            after = relocated_document(path, path, before.decode(), root, original_task, task_destination, original_spec, spec_destination if move_spec else original_spec, current_index=True).encode()
        if after != before:
            recovery_path = pointer_snapshot_path(root, journal, relative, before)
            copy_snapshot(path, recovery_path, root)
            result.append({'path': relative, 'before_sha256': digest(before), 'after_sha256': digest(after),
                           'after_text': after.decode(), 'snapshot': str(recovery_path)})
    return result


def apply_pointer_plans(root: Path, plans: list[dict]) -> None:
    for plan in plans:
        path = safe_path(root / plan['path'], root)
        current = digest(path.read_bytes())
        require(current in {plan['before_sha256'], plan['after_sha256']}, 'current-link-changed', 'Current knowledge pointer changed during archival')
        if current != plan['after_sha256']:
            require(digest(plan['after_text'].encode()) == plan['after_sha256'], 'journal-invalid', 'Pointer operation digest differs')
            atomic_write(path, plan['after_text'].encode(), root)


BACKTICK_RUN = re.compile(r'`+')
INLINE_LINK = re.compile(r'(\[[^\]\n]*\]\()(<[^>\n]+>|[^\s)\n]+)((?:[ \t]+[\"\'][^\n]*?[\"\'])?\))')
REFERENCE_LINK = re.compile(r'(^\s*\[[^\]\n]+\]:\s*)(<[^>\n]+>|[^\s\n]+)()')


def code_masked(line: str) -> str:
    """Return the line with every inline code span's characters replaced by 'x' (same length).

    A backtick run opens a span closed by the next run of the same length; a backslash-escaped
    backtick outside a span opens nothing.
    """
    masked = list(line)
    position = 0
    while True:
        opening = BACKTICK_RUN.search(line, position)
        if opening is None:
            return ''.join(masked)
        start = opening.start()
        escapes = len(line[:start]) - len(line[:start].rstrip('\\'))
        if escapes % 2:
            start += 1
            if start == opening.end():
                position = opening.end()
                continue
        run = line[start:opening.end()]
        closing = re.compile(r'(?<!`)' + run + r'(?!`)').search(line, opening.end())
        if closing is None:
            position = opening.end()
            continue
        masked[start:closing.end()] = 'x' * (closing.end() - start)
        position = closing.end()


def relocate_outside_code(line: str, replace: Callable[[re.Match[str]], str]) -> str:
    """Apply link relocation only where the link's syntax lies outside inline code spans."""
    masked = code_masked(line)
    for pattern in (INLINE_LINK, REFERENCE_LINK):
        pieces: list[str] = []
        last = position = 0
        while (found := pattern.search(masked, position)) is not None:
            original = pattern.fullmatch(line, found.start(), found.end())
            if original is None:
                # The masked match began at a bracket whose span crosses code; retry from the next one.
                position = found.start() + 1
                continue
            pieces.append(line[last:found.start()])
            pieces.append(replace(original))
            last = position = found.end()
        pieces.append(line[last:])
        rebuilt = ''.join(pieces)
        if rebuilt != line:
            masked = code_masked(rebuilt)
        line = rebuilt
    return line


def source_repository(root: Path, journal: dict) -> dict | None:
    return next((repo for repo in journal.get('repositories', []) if repo['path'] == str(root)), None)


def historical_source_url(repository: dict, root: Path, target: Path, revision: str) -> str | None:
    authority = repository.get('hosting_identity') or {}
    slug = authority.get('repository', '')
    if authority.get('host') != 'github.com' or not isinstance(slug, str) or not re.fullmatch(
            r'[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]+', slug) or slug.endswith(('/.', '/..')):
        return None
    if commit(root, revision) != revision or not ancestor(root, revision, repository['integration']['tip']):
        return None
    relative = target.relative_to(root).as_posix()
    entry = git(root, 'ls-tree', '-z', '--full-tree', revision, '--', ':(literal)' + relative)
    metadata, _, name = entry.partition('\t')
    if name != relative + '\0' or not re.fullmatch(r'100(?:644|755) blob [0-9a-f]{40}', metadata):
        return None
    return f'https://github.com/{slug}/blob/{revision}/' + quote(relative, safe='/._-~')


def relocated_document(source: Path, destination: Path, value: str, root: Path,
                       task_source: Path, task_destination: Path, spec_source: Path,
                       spec_destination: Path, *, current_index: bool = False,
                       source_repository: dict | None = None,
                       exists: Callable[[Path], bool] | None = None) -> str:
    """Relocate Markdown destinations while preserving prose and protected history.

    Link targets are looked up on disk, or only with `exists` when it is given.
    """
    fence: str | None = None
    historical = False
    implementation_review = False
    review_revision: str | None = None
    result: list[str] = []
    for line in value.splitlines(keepends=True):
        marker = re.match(r'^\s*(`{3,}|~{3,})', line)
        if marker:
            run = marker.group(1)
            if fence is None:
                fence = run[0]
            elif run[0] == fence:
                fence = None
            result.append(line)
            continue
        if current_index and line.startswith('#'):
            historical = bool(re.search(r'\b(?:history|historical|snapshots?|archive log)\b', line, re.I))
        if fence or historical:
            result.append(line)
            continue

        if source_repository is not None:
            if line.startswith('#'):
                implementation_review = bool(re.fullmatch(
                    r'### Implementation review — [0-9]{4}-[0-9]{2}-[0-9]{2}(?: \(preserved verbatim\))?', line.rstrip('\r\n')))
                review_revision = None
            scope = re.match(r'^- \*\*Verified source scope:\*\* main at `([0-9a-f]{40})`;', line)
            if implementation_review and scope:
                require(review_revision in (None, scope[1]), 'archive-link-broken',
                        f'Conflicting historical source scopes in {source}')
                review_revision = scope[1]

        def replace(match: re.Match[str]) -> str:
            raw = match.group(2)
            angled = raw.startswith('<') and raw.endswith('>')
            target = raw[1:-1] if angled else raw
            parsed = urlsplit(target)
            if parsed.scheme or parsed.netloc or not parsed.path:
                return match.group(0)
            old_target = Path(os.path.abspath(source.parent / unquote(parsed.path)))
            mapped = old_target
            if old_target == spec_source:
                mapped = spec_destination
            elif old_target.is_relative_to(task_source):
                mapped = task_destination / old_target.relative_to(task_source)
            affected = mapped != old_target
            # A document kept in place is affected only by links whose target moves.
            if (current_index or source == destination) and not affected:
                return match.group(0)
            if exists is None:
                safe_path(old_target, root)
            is_present = exists or Path.exists
            if is_present(old_target) or is_present(mapped):
                replacement = quote(os.path.relpath(mapped, destination.parent), safe='/._-~')
            else:
                replacement = None
                if source_repository is not None and review_revision and line.startswith('- **Sources:** '):
                    replacement = historical_source_url(source_repository, root, old_target, review_revision)
                require(replacement, 'archive-link-broken', f'Broken relative Markdown link in {source}: {target}')
            if parsed.query:
                replacement += '?' + parsed.query
            if parsed.fragment:
                replacement += '#' + parsed.fragment
            return match.group(1) + ('<' + replacement + '>' if angled else replacement) + match.group(3)

        # Inline and reference-style Markdown links; titles/prose remain outside the destination group.
        # Inline code spans are literal text, like fences: their contents are never links.
        result.append(relocate_outside_code(line, replace))
    return ''.join(result)


def moving_link_plans(root: Path, journal: dict, task: Path, spec: Path,
                      task_destination: Path, spec_destination: Path,
                      exists: Callable[[Path], bool] | None = None) -> list[dict]:
    result: list[dict] = []
    # Checkpoint evidence is digest-bound; snapshot and move it without rewriting links.
    sources = [(task / name, task_destination / name, 'task', name) for name in journal['manifest']['task_files']
               if name.endswith('.md') and name not in {'state.md', 'state-archive.md'}
               and Path(name).parts[0] != 'checkpoints'
               and not any(part.casefold() in {'history', 'archive', 'snapshots'} for part in Path(name).parts)]
    state = task / 'state.md'
    state_proposed = relocated_document(state, task_destination / 'state.md', text(state), root, task, task_destination, spec, spec_destination,
                                        exists=exists)
    require(state_proposed == text(state), 'protected-state-link-relocation-required', 'A protected state Markdown link needs relocation; preserve the audit and resolve its current pointer explicitly before archival')
    sources.append((spec, spec_destination, 'spec', 'spec.md'))
    repository = source_repository(root, journal)
    for source, destination, kind, name in sources:
        before = text(source, preserve_newlines=True)
        origin = Path(journal['task_original']) / name if kind == 'task' else Path(journal['spec_original'])
        after = relocated_document(origin, destination, before, root, Path(journal['task_original']), task_destination,
                                   Path(journal['spec_original']), spec_destination,
                                   source_repository=repository if kind == 'spec' and origin != destination else None,
                                   exists=exists)
        if after != before:
            result.append({'kind': kind, 'name': name, 'before_sha256': digest(before.encode()),
                           'after_sha256': digest(after.encode()), 'after_text': after})
    return result


def apply_moving_links(root: Path, journal: dict, task: Path, spec: Path) -> None:
    for plan in journal.get('archive_intent', {}).get('moving_links', []):
        path = task / plan['name'] if plan['kind'] == 'task' else spec
        current = digest(path.read_bytes())
        require(current in {plan['before_sha256'], plan['after_sha256']}, 'protected-content-changed', 'Moving Markdown source changed after its journaled link plan')
        require(digest(plan['after_text'].encode()) == plan['after_sha256'], 'journal-invalid', 'Moving link plan digest differs')
        if current != plan['after_sha256']:
            atomic_write(path, plan['after_text'].encode(), root)


def pointer_snapshot_path(root: Path, journal: dict, relative: str, before: bytes) -> Path:
    """Keep earlier accepted snapshots when an interrupted plan predates a new index."""
    directory = Path(journal['snapshot_path']) / 'current-links'
    original = safe_path(directory / relative, root)
    if original.is_file():
        previous = digest(original.read_bytes())
        current = digest(before)
        history = journal.get('knowledge_change_history', [])
        accepted = journal.get('knowledge_changes', [])
        if (previous != current
                and any(row['path'] == relative and row['after_sha256'] == previous
                        for generation in history for row in generation)
                and any(row['path'] == relative and row['after_sha256'] == current for row in accepted)):
            return directory / current / relative
    return original
