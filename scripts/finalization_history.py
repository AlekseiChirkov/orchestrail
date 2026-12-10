"""Read an earlier completed phase against its immutable specification evidence."""
from __future__ import annotations

from datetime import date
from pathlib import Path
import re

from finalization_archive import integrity, journal_files, relocated_document, source_repository, spec_eligible, validate_journal_document
from finalization_evidence import commit, git, git_blob
from finalization_recovery import check_verified
from finalization_relocation import JOURNAL_LIMIT, json_object, read_regular, spec_blob
from finalization_support import Refusal, digest, field, require, safe_path, section, visible_lines


INVALID = 'completed-phase-history-invalid'
SPEC_LIMIT = 16 * 1024 * 1024
STATE_LIMIT = 4 * 1024 * 1024
COMPLETION = re.compile(rb'---\nstatus: done\ncompleted_task: ([^/\r\n\x00]+)\ncompleted_at: (\d{4}-\d{2}-\d{2})\n---\n')


def journal_records(root: Path) -> list[tuple[Path, dict, bytes]]:
    records = []
    for path in journal_files(root):
        raw = read_regular(path, JOURNAL_LIMIT, root)
        journal = json_object(raw)
        validate_journal_document(root, path, journal)
        records.append((path, journal, raw))
    return records


def task_journal(root: Path, task: Path, records: list[tuple[Path, dict, bytes]]) -> tuple[Path, dict, bytes]:
    original = root / '.ai/tasks/todo' / task.name
    require(task.parent == root / '.ai/tasks/completed' and task.is_dir() and not safe_path(original, root).exists(),
            INVALID, 'Select the exact archived task directory without a competing original directory')
    matches = [record for record in records if {original, task} & {
        Path(record[1]['task_original']), Path(record[1]['task_current'])}]
    require(len(matches) == 1, INVALID, 'Expected exactly one archived task journal')
    path, journal, raw = matches[0]
    require(journal['task_original'] == str(original) and journal['task_current'] == str(task)
            and journal['complete'] is True and journal['outcomes'].get('archival') == 'complete'
            and journal['outcomes'].get('recovery') == 'verified'
            and journal['snapshot_path'] == str(path.parent / 'snapshot'),
            INVALID, 'Journal does not bind a completed archived task and verified recovery')
    require(check_verified(journal, root, path), INVALID, 'Archived task recovery is unavailable')
    return path, journal, raw


def phase_state(root: Path, task: Path, spec: Path, phase: int, count: int, *, archived: bool) -> str:
    state = read_regular(task / 'state.md', STATE_LIMIT, root).decode('utf-8')
    require(field(state, 'spec_path', top=True) == spec.relative_to(root).as_posix()
            and field(state, 'active_phase', top=True) == str(phase)
            and field(state, 'spec_phase_count', top=True) == str(count),
            INVALID, 'Task state does not bind to the expected specification phase')
    phases = section(state, '## Phases')
    markers = ('execution', 'validation', 'finalization') if archived else ('execution', 'validation')
    for name in markers:
        require(re.findall(r'^- ' + name + r':\s*(.*?)\s*$', phases, re.M) == ['complete'],
                INVALID, f'The task has no unique completed {name} phase')
    return state


def successor_snapshot(root: Path, active: Path, archived: Path, live: Path, current: bytes,
                       successor: str, phases: int, records: list[tuple[Path, dict, bytes]]) -> tuple[bytes, Path | None, bytes]:
    task = root / '.ai/tasks/todo' / successor
    completed = root / '.ai/tasks/completed' / successor
    if live == active:
        require(task.is_dir() and not safe_path(completed, root).exists(), INVALID, 'Expected one active final-phase task')
        phase_state(root, task, active, phases, phases, archived=False)
        eligible, reason = spec_eligible(root, task, active, {'spec_original': str(active)})
        require(eligible, INVALID, f'The final phase does not establish complete specification scope: {reason}')
        head = commit(root, 'HEAD')
        require(Path(git(root, 'rev-parse', '--show-toplevel')) == root and head is not None
                and git_blob(root, spec_blob(root, head, active.relative_to(root).as_posix())) == current
                and commit(root, 'HEAD') == head, INVALID, 'The active completed specification differs from its tracked revision')
        return current, None, b''
    path, journal, raw = task_journal(root, completed, records)
    claims = [record[0] for record in records
              if archived in {Path(record[1]['spec_original']), Path(record[1]['spec_current'])}]
    require(claims == [path], INVALID, 'Expected one journal claiming the archived specification')
    intent = journal['archive_intent']
    require(journal['spec_original'] == str(active) and journal['spec_current'] == str(archived)
            and intent.get('move_spec') is True and intent.get('spec_status') == 'complete'
            and intent.get('spec_destination') == str(archived) and intent.get('task_destination') == str(completed),
            INVALID, 'The final-phase journal does not prove the canonical specification archive')
    phase_state(root, completed, archived, phases, phases, archived=True)
    saved = read_regular(Path(journal['snapshot_path']) / 'spec.md', SPEC_LIMIT, root)
    expected = relocated_document(active, archived, saved.decode('utf-8'), root, task, completed, active, archived,
                                  source_repository=source_repository(root, journal)).encode()
    require(current == expected, INVALID, 'Archived specification differs outside the mechanical link relocation')
    integrity(root, completed, archived, journal, indexes=False, current_knowledge=False)
    return saved, path, raw


def inspect_completed_phase(root: Path, selected: Path) -> dict:
    try:
        task = safe_path(selected if selected.is_absolute() else root / selected, root)
        records = journal_records(root)
        path, journal, raw = task_journal(root, task, records)
        active = safe_path(Path(journal['spec_original']), root)
        archived = safe_path(root / '.ai/specs/completed' / active.name, root)
        intent = journal['archive_intent']
        require(active.parent == root / '.ai/specs' and active.suffix == '.md'
                and journal['spec_current'] == str(active) and intent.get('task_destination') == str(task)
                and intent.get('spec_destination') == str(archived) and intent.get('move_spec') is False
                and intent.get('spec_status') in {'active-other-phases', 'unfinished-scope'},
                INVALID, 'Earlier phase did not record an incomplete shared specification')
        snapshot = Path(journal['snapshot_path']) / 'spec.md'
        original = read_regular(snapshot, SPEC_LIMIT, root)
        original_text = '\n'.join(visible_lines(original.decode('utf-8')))
        phases = [int(number) for number in re.findall(r'^#{2,3} Phase ([1-9][0-9]*)\b', original_text, re.M)]
        require(len(phases) > 1 and sorted(phases) == list(range(1, len(phases) + 1)),
                INVALID, 'Original specification does not declare distinct contiguous phases')
        state = read_regular(task / 'state.md', STATE_LIMIT, root).decode('utf-8')
        original_phase = field(state, 'active_phase', top=True)
        require(original_phase in {str(n) for n in phases if n < len(phases)},
                INVALID, 'The archived task is not an earlier phase of this specification')
        phase_state(root, task, active, int(original_phase), len(phases), archived=True)
        integrity(root, task, snapshot, journal, indexes=False, current_knowledge=False)

        require(active.exists() != archived.exists(), INVALID, 'Expected exactly one canonical specification location')
        current_path = active if active.exists() else archived
        current = read_regular(current_path, SPEC_LIMIT, root)
        if current_path == archived or current != original:
            completion = COMPLETION.match(current)
            require(completion is not None, INVALID, 'Expected a recorded final-phase task')
            successor = completion[1].decode('utf-8')
            require(successor not in {'.', '..'}, INVALID, 'Invalid final-phase task basename')
            saved, successor_path, successor_raw = successor_snapshot(root, active, archived, current_path, current,
                                                                      successor, len(phases), records)
            header = COMPLETION.match(saved)
            require(header is not None and header[1].decode() == successor and saved[header.end():] == original,
                    INVALID, 'Final-phase completion must preserve the original requirements byte for byte')
            date.fromisoformat(header[2].decode('ascii'))
            if successor_path is not None:
                require(read_regular(successor_path, JOURNAL_LIMIT, root) == successor_raw, INVALID,
                        'Successor journal changed during inspection')
        require(read_regular(path, JOURNAL_LIMIT, root) == raw
                and read_regular(current_path, SPEC_LIMIT, root) == current,
                INVALID, 'Earlier journal or specification changed during inspection')
    except (Refusal, OSError, ValueError, TypeError, KeyError, IndexError) as error:
        reason = error.reason if isinstance(error, Refusal) else str(error)
        raise Refusal(INVALID, reason) from error
    return {'schema_version': 1, 'command': 'inspect', 'status': 'ready', 'failures': [],
            'resolution': {'task_path': str(task), 'spec_path': str(current_path),
                           'original_task_path': journal['task_original']},
            'id': journal['id'], 'journal_path': str(path), 'revision': digest(raw),
            'completed_phase_history': 'verified-read-only', 'complete': False}
