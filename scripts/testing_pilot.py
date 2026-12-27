"""Private matched trial ledger for a trusted evaluator.

Freeze the shared protocol before disclosure. The evaluator verifies role identities,
isolates authors and records native observations against the sealed bytes in event
order. Keep report snapshots private. Only publish sanitized aggregates.
"""

import re
from copy import deepcopy
from hashlib import sha256
from math import isfinite


ARMS = ("ordinary", "enabled", "bmad")
METRICS = ("seconds", "tokens", "runtime", "tests", "routing_errors")
SERIOUS = ("critical", "serious", "high")
SEVERITIES = SERIOUS + ("medium", "low", "minor")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def text(value):
    return isinstance(value, str) and bool(value.strip())


def required(record, fields):
    require(isinstance(record, dict) and all(text(record.get(k)) for k in fields.split()),
            "missing protocol fields")


def validate(plan):
    required(plan, "baseline evaluator tools budget window acceptance")
    methods = plan.get("methods")
    required(methods, "ordinary enabled bmad")
    require(set(methods) == set(ARMS), "unmatched methods")
    roles = plan.get("roles")
    require(isinstance(roles, dict) and roles.keys() >= {"author", "reviewer"}, "missing roles")
    for pair in roles.values():
        require(pair is None or (isinstance(pair, (list, tuple)) and len(pair) == 2
                                 and all(x is None or text(x) for x in pair)), "invalid settings")
    tasks = plan.get("tasks")
    short = plan.get("panel") == "short"
    require("panel" not in plan or short, "invalid panel")
    require(isinstance(tasks, dict) and len(tasks) >= 2, "missing tasks")
    if short:
        require(all(re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", key) for key in tasks), "invalid task key")
    require(short or set(tasks) in ({"financial", "operational"},
                                                       {"access", "operational"}), "unmatched risks")
    for task in tasks.values():
        required(task, "task requirements interface healthy")
        if short:
            require(task.get("triggers") == [], "short task has triggers")
        faults = task.get("faults")
        require(isinstance(faults, dict) and faults, "missing panel")
        for name, fault in faults.items():
            required(fault, "severity assertion behavior consequence")
            require(text(name) and isinstance(fault.get("mandatory"), bool), "invalid fault")
            require(not short or fault["severity"] not in SERIOUS, "material short fault")
            require(fault["severity"] in SEVERITIES, "invalid fault severity")
            require(fault["severity"] not in SERIOUS or fault["mandatory"],
                    "material faults require a mandatory guarantee")
    require(len({task["task"] for task in tasks.values()}) == len(tasks), "duplicate task")


def classify(fault, observation):
    if not isinstance(observation, dict):
        return "missing"
    healthy = observation.get("healthy")
    if healthy == "fail":
        return "false_failure"
    if healthy != "pass":
        return healthy if healthy in ("timeout", "nonportable", "infrastructure", "fixture") else "missing"
    if observation.get("assertion") != fault["assertion"]:
        return "unrelated assertion"
    faulty = observation.get("faulty")
    if faulty == "fail":
        return "detected"
    if faulty == "pass":
        return "missed"
    return faulty if faulty in ("timeout", "nonportable", "infrastructure", "fixture") else "missing"


def totals(rows):
    accepted = sum(row["accepted"] for row in rows)
    result = dict(accepted=accepted)
    for key in ("seconds", "tokens"):
        values = [row[key] for row in rows]
        total = sum(values) if None not in values else None
        result[key] = total
        result[key + "_per_accepted"] = total / accepted if accepted and total is not None else None
    return result


class Pilot:
    def __init__(self, protocol):
        validate(protocol)
        self._plan = deepcopy(protocol)
        self._holds = {}
        self._rows = {}
        self._versions = {protocol["methods"]["enabled"]}
        for risk, task in self._plan["tasks"].items():
            self._rows[risk] = {
                arm: dict.fromkeys(METRICS) | dict(
                    status="pending", accepted=False, guarantees=None, recovery={}, detections=[],
                    misses=[], serious_misses=[], false_failures=[],
                    inconclusive=dict.fromkeys(task["faults"], "missing"))
                for arm in ARMS}

    def _row(self, risk, arm, status):
        row = self._rows.get(risk, {}).get(arm)
        require(row and row["status"] == status, "unexpected trial phase")
        return row

    def _held(self, risk):
        return any(s in ("project", risk) for s in self._holds.values())

    def begin(self, risk, arm, author):
        row = self._row(risk, arm, "pending")
        require(text(author) and author != self._plan["evaluator"], "independent author required")
        require(arm == "ordinary" or not self._held(risk), "enrollment suspended")
        require(all(author not in (other.get("reviewer"), other.get("author"))
                    for other in self._rows[risk].values()), "arm exposure")
        row.update(status="started", author=author)

    def seal(self, risk, arm, tests):
        row = self._row(risk, arm, "started")
        require(isinstance(tests, bytes) and tests, "missing test bytes")
        digest = sha256(tests).hexdigest()
        row.update(status="sealed", digest=digest)
        return digest

    def finish(self, risk, arm, reviewer, evidence):
        """Record one intake-to-disposition attempt including all rework and reruns."""
        status = evidence.get("status")
        require(status in ("accepted", "rejected", "timeout", "terminated"), "invalid disposition")
        controls = evidence.get("controls", {})
        phase = "sealed" if controls or evidence.get("digest") or status == "accepted" else "started"
        row = deepcopy(self._row(risk, arm, phase))
        require(row.get("digest") == evidence.get("digest"), "stale tests")
        require(text(reviewer) and all(r.get("author") != reviewer for r in self._rows[risk].values()),
                "independent disposition required")
        faults = self._plan["tasks"][risk]["faults"]
        require(isinstance(controls, dict) and controls.keys() <= faults.keys(), "foreign fault")
        for key in METRICS:
            value = evidence.get(key)
            numeric = (int, float) if key in ("seconds", "runtime") else (int,)
            require(value is None or (type(value) in numeric and isfinite(value) and value >= 0), key)
            row[key] = value
        guarantees = evidence.get("guarantees")
        if guarantees is not None:
            require(isinstance(guarantees, list) and all(map(text, guarantees)), "invalid guarantees")
            row["guarantees"] = sorted(set(guarantees))
        row.update(status=status, reviewer=reviewer, inconclusive={}, controls=deepcopy(controls),
                   cause=evidence.get("cause", "unknown"), scope=evidence.get("scope", "unknown"))
        require(row["cause"] in ("selection", "design", "fixture", "unknown")
                and row["scope"] in ("local", "shared", "unknown"), "invalid disposition scope")
        for name, fault in faults.items():
            verdict = classify(fault, controls.get(name))
            if verdict == "detected":
                row["detections"].append(name)
            elif verdict == "false_failure":
                row["false_failures"].append(name)
            elif verdict == "missed":
                row["misses"].append(name)
                if fault["severity"] in SERIOUS:
                    row["serious_misses"].append(name)
                if fault["mandatory"]:
                    local = row["scope"] == "local" and row["cause"] != "unknown"
                    self._holds[risk, arm, name] = risk if local else "project"
            else:
                row["inconclusive"][name] = status if name not in controls and status in (
                    "timeout", "terminated") else verdict
        row["accepted"] = (status == "accepted" and not row["false_failures"]
                           and not row["inconclusive"] and not self._held(risk))
        self._rows[risk][arm] = row

    def recover(self, risk, arm, name, *, original, fresh, case, correction, reviewer,
                version=None, cause=None):
        """Supply independently verified observations for one corrected guarantee."""
        key = risk, arm, name
        require(key in self._holds, "no open miss")
        row = self._rows[risk][arm]
        task = self._plan["tasks"][risk]
        fault = task["faults"][name]
        require(text(reviewer) and all(reviewer != other.get("author")
                                       for other in self._rows[risk].values()), "dependent recovery")
        require(text(correction) and text(case) and case not in task["faults"]
                and case not in (t["task"] for t in self._plan["tasks"].values())
                and all(case != proof["case"] for group in self._rows.values()
                        for other in group.values() for proof in other["recovery"].values()),
                "fresh case and correction required")
        require(all(classify(fault, o) == "detected" for o in (original, fresh)), "unverified recovery")
        if cause is None:
            cause = row["cause"]
        require(cause in ("selection", "design", "fixture") and row["cause"] in (cause, "unknown"),
                "resolve cause before restart")
        if cause == "selection":
            require(text(version) and version not in self._versions, "new selection version required")
            self._versions.add(version)
        else:
            require(version is None, "unexpected selection change")
        row["recovery"][name] = deepcopy(dict(original=original, fresh=fresh, case=case,
                                              reviewer=reviewer, correction=correction,
                                              cause=cause, version=version))
        del self._holds[key]

    def report(self):
        attempts = deepcopy(self._rows)
        gains = []
        comparable = all(pair and all(pair) for pair in self._plan["roles"].values())
        for risk, group in attempts.items():
            for arm, row in group.items():
                for other, baseline in group.items():
                    for name in set(row["detections"]).intersection(baseline["misses"]):
                        fault = self._plan["tasks"][risk]["faults"][name]
                        cost = {k: row[k] - baseline[k] if None not in (row[k], baseline[k]) else None
                                for k in ("seconds", "tokens")}
                        gains.append(dict(risk=risk, arm=arm, versus=other, fault=name,
                                          consequence=fault["consequence"], incremental=cost))
            for row in group.values():
                if self._held(risk):
                    row["accepted"] = False
                if (row["status"] not in ("accepted", "rejected") or row["inconclusive"]
                        or row["guarantees"] is None or any(row[k] is None for k in METRICS)):
                    comparable = False
        summary = {arm: totals([group[arm] for group in attempts.values()]) for arm in ARMS}
        comparable = comparable and all(t["accepted"] for t in summary.values())
        short = None
        if comparable and self._plan.get("panel") == "short":
            short = dict(tasks=list(attempts), totals=summary)
        return dict(protocol=deepcopy(self._plan), attempts=attempts, totals=summary,
                    suspended=sorted(set(self._holds.values())), short=short, rollout=False, gains=gains,
                    comparable=comparable)
