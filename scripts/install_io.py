"""No-follow filesystem operations and exact JSON helpers for installation."""
from contextlib import contextmanager, ExitStack
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import time
import uuid

ABSENT = {'type': 'absent'}
DIRECTORY = {'type': 'directory', 'device': None, 'inode': None}
NAME = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*')
FLAGS = os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY


class Failure(Exception):
    def __init__(self, code, path=None, message=None, status=2):
        self.code, self.path, self.message, self.status = code, path, message or code, status
        super().__init__(f'install: {code}: {path or "-"}: {self.message}')


def require(condition):
    if not condition:
        raise ValueError('invalid record')


def exact(row, keys):
    require(isinstance(row, dict) and row.keys() == set(keys.split()))
    if 'schema_version' in row:
        require(type(row['schema_version']) is int and row['schema_version'] == 1)


def decode(data):
    def unique(pairs):
        record = dict(pairs)
        require(len(record) == len(pairs))
        return record
    return json.loads(data.decode(), object_pairs_hook=unique, parse_constant=lambda _: require(False))


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def sha(data):
    return hashlib.sha256(data).hexdigest() if data is not None else None


def digest(value):
    require(isinstance(value, str) and re.fullmatch('[0-9a-f]{64}', value))


def normalized(value, *, absolute=True):
    path = Path(value)
    require(path.is_absolute() == absolute and str(path) == value and value not in ('.', '/')
            and '..' not in path.parts and not value.startswith('//') and '\0' not in value)
    return path


def validate_image(image):
    kind = image['type']
    if kind == 'file':
        exact(image, 'type sha256 mode')
        digest(image['sha256'])
        require(re.fullmatch('[0-7]{4}', image['mode']))
    elif kind == 'directory':
        exact(image, 'type device inode')
        require(image == DIRECTORY or all(type(image[k]) is int and image[k] >= 0 for k in ('device', 'inode')))
    elif kind == 'symlink':
        exact(image, 'type target')
        require(isinstance(image['target'], str) and image['target'] and '\0' not in image['target'])
    else:
        require(image == ABSENT)


def file_image(data, mode='0644'):
    return dict(type='file', sha256=sha(data), mode=mode)


def directory(info):
    return dict(type='directory', device=info.st_dev, inode=info.st_ino)


def fault(point):
    if os.getenv('ORCHESTRAIL_INSTALL_TEST_FAULT') == point:
        raise Failure('io-error', message='interrupted transaction', status=4)


def pause(number):
    value = os.getenv('ORCHESTRAIL_INSTALL_TEST_PAUSE', '')
    prefix = f'before-write:{number}:'
    if value.startswith(prefix):
        deadline = time.monotonic() + 30
        while not Path(value[len(prefix):]).exists() and time.monotonic() < deadline:
            time.sleep(0.025)


def inspect_at(fd, name):
    try:
        info = os.stat(name, dir_fd=fd, follow_symlinks=False)
    except FileNotFoundError:
        return ABSENT, None
    if stat.S_ISREG(info.st_mode):
        with os.fdopen(os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd), 'rb') as stream:
            require(os.path.samestat(info, os.fstat(stream.fileno())))
            data = stream.read()
        return file_image(data, f'{stat.S_IMODE(info.st_mode):04o}'), data
    if stat.S_ISDIR(info.st_mode):
        return directory(info), None
    if stat.S_ISLNK(info.st_mode):
        return dict(type='symlink', target=os.readlink(name, dir_fd=fd)), None
    return {'type': 'other'}, None


class Files:
    """Hold observed directory identities and reopen the full chain before mutations."""
    def __init__(self):
        self.parents = {}
        self.projection = {}

    @contextmanager
    def open_dir(self, path):
        fd = os.open('/', FLAGS)
        try:
            current = Path('/')
            for part in path.parts[1:]:
                current /= part
                try:
                    nxt = os.open(part, FLAGS, dir_fd=fd)
                except OSError as exc:
                    if isinstance(exc, FileNotFoundError):
                        raise
                    code = 'symlink-in-path' if current.is_symlink() else 'type-changed'
                    raise Failure(code, current, status=1) from exc
                os.close(fd)
                fd = nxt
                image = directory(os.fstat(fd))
                if self.parents.setdefault(current, image) != image:
                    raise Failure('target-changed', current, status=4)
            yield fd
        finally:
            os.close(fd)

    def read(self, path):
        if path in self.projection:
            return self.projection[path]
        try:
            with self.open_dir(path.parent) as fd:
                return inspect_at(fd, path.name)
        except FileNotFoundError:
            return ABSENT, None

    def private(self, path, code):
        try:
            image, data = self.read(path)
            if image != ABSENT:
                require(image['type'] == 'file' and (path in self.projection or path.lstat().st_uid == os.geteuid()))
            return data
        except (OSError, ValueError, Failure) as exc:
            raise Failure(code, path) from exc

    def owner(self, path, *, write=False):
        for item in (path, path.parent):
            while not os.path.lexists(item):
                item = item.parent
            if item.lstat().st_uid != os.geteuid() or str(item) == os.getenv('ORCHESTRAIL_INSTALL_TEST_FOREIGN_UID'):
                raise Failure('foreign-owner', item, status=1)
        if write and not os.access(item, os.W_OK | os.X_OK, effective_ids=True):
            raise Failure('target-not-writable', item, status=3)

    def mkdirs(self, path, mode=0o700):
        if path == Path('/'):
            return
        current, _ = self.read(path)
        if current == ABSENT:
            self.mkdirs(path.parent, mode)
            self.change(path, ABSENT, DIRECTORY, mode=mode)
        elif current['type'] != 'directory':
            raise Failure('symlink-in-path', path, status=1)

    def change(self, path, old, new, data=None, temporary=None, *, mode=0o755, check=None):
        with self.open_dir(path.parent) as fd:
            def compare():
                with self.open_dir(path.parent) as current:
                    if not os.path.samestat(os.fstat(fd), os.fstat(current)) or inspect_at(fd, path.name)[0] != old:
                        raise Failure('target-changed', path, status=4)
                self.owner(path, write=True)
                if check:
                    check()
            compare()
            if new == ABSENT:
                if old['type'] == 'directory':
                    os.rmdir(path.name, dir_fd=fd)
                    self.parents.pop(path, None)
                else:
                    os.unlink(path.name, dir_fd=fd)
            elif new['type'] == 'directory':
                os.mkdir(path.name, mode, dir_fd=fd)
            else:
                tmp = temporary or f'.{path.name}.tmp-{uuid.uuid4().hex[:16]}'
                if new['type'] == 'symlink':
                    os.symlink(new['target'], tmp, dir_fd=fd)
                else:
                    require(data is not None and sha(data) == new['sha256'])
                    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
                    with os.fdopen(os.open(tmp, flags, 0o600, dir_fd=fd), 'wb') as stream:
                        stream.write(data)
                        stream.flush()
                        os.fchmod(stream.fileno(), int(new['mode'], 8))
                        os.fsync(stream.fileno())
                compare()
                if inspect_at(fd, tmp)[0] != new:
                    raise Failure('target-changed', path.parent / tmp, status=4)
                os.replace(tmp, path.name, src_dir_fd=fd, dst_dir_fd=fd)
            os.fsync(fd)
            return inspect_at(fd, path.name)[0]

    def save(self, path, data, expected):
        old, previous = self.read(path)
        if old['type'] not in ('absent', 'file') or sha(previous) != expected:
            raise Failure('target-changed', path, status=4)
        if data != previous:
            self.change(path, old, file_image(data, '0600') if data is not None else ABSENT, data)

    @contextmanager
    def locks(self, paths, project=False):
        deadline = time.monotonic() + 5
        with ExitStack() as stack:
            for path in sorted(paths, key=lambda p: not p.exists()):
                if project:
                    fd = stack.enter_context(self.open_dir(path))
                else:
                    self.mkdirs(path.parent)
                    with self.open_dir(path.parent) as parent:
                        fd = os.open(path.name, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK,
                                     0o600, dir_fd=parent)
                        stack.callback(os.close, fd)
                        info = os.fstat(fd)
                        require(stat.S_ISREG(info.st_mode) and info.st_uid == os.geteuid())
                while True:
                    try:
                        fcntl.flock(fd, fcntl.LOCK_NB | fcntl.LOCK_EX)
                        break
                    except BlockingIOError:
                        if time.monotonic() >= deadline:
                            raise Failure('installer-busy', path, status=3)
                        time.sleep(.025)
                if not os.path.samestat(os.fstat(fd), path.lstat()):
                    raise Failure('target-changed', path, status=4)
            yield
