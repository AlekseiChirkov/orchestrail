#!/usr/bin/env python3
"""Append matched observations after replay under an exclusive lock."""
import argparse
import base64
import fcntl
import hashlib
import json
import os
from pathlib import Path
import stat
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from testing_pilot import Pilot, require

OPERATIONS = ("begin", "seal", "finish", "recover")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def apply(pilot, operation, arguments):
    require(operation in OPERATIONS and isinstance(arguments, dict), "invalid event")
    if operation == "seal":
        arguments = dict(arguments, tests=base64.b64decode(arguments["tests"], validate=True))
    return getattr(pilot, operation)(**arguments)


def append(stream, event):
    row = dict(event, checksum=digest(json.dumps(event, sort_keys=True).encode()))
    raw = json.dumps(row).encode() + b"\n"
    stream.write(raw)
    stream.flush()
    os.fsync(stream.fileno())
    return digest(raw)


def process(args, request):
    descriptor = os.open(args.ledger, os.O_RDWR | os.O_APPEND | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, "a+b") as stream:
        fcntl.flock(descriptor, fcntl.LOCK_EX)
        info = os.fstat(descriptor)
        require(stat.S_ISREG(info.st_mode) and stat.S_IMODE(info.st_mode) == 0o600
                and info.st_nlink == 1, "private ledger required")
        data = args.config.read_bytes()
        header = dict(protocol=json.loads(data), sha256=digest(data))
        pilot = Pilot(header["protocol"])
        stream.seek(0)
        previous = None
        count = 0
        for count, raw in enumerate(stream, 1):
            event = json.loads(raw)
            checksum = event.pop("checksum")
            require(raw.endswith(b"\n") and checksum == digest(json.dumps(event, sort_keys=True).encode()),
                    "damaged ledger")
            if previous is None:
                require(event == header, "protocol changed")
            else:
                require(event["sequence"] == count - 1 and event["previous"] == previous, "broken chain")
                apply(pilot, event["operation"], event["arguments"])
            previous = digest(raw)
        if previous is None:
            previous = append(stream, header)
        if args.operation == "report":
            require(request == {}, "report takes no arguments")
            return pilot.report()
        result = apply(pilot, args.operation, request)
        append(stream, dict(sequence=max(1, count), previous=previous, operation=args.operation, arguments=request))
        return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("config", type=Path)
    parser.add_argument("--ledger", type=Path, required=True)
    parser.add_argument("operation", choices=(*OPERATIONS, "report"))
    args = parser.parse_args()
    try:
        print(json.dumps(dict(ok=True, result=process(args, json.load(sys.stdin)))))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        print(json.dumps(dict(ok=False, error=str(error))))
        sys.exit(1)
