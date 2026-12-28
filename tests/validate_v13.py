"""Wire checks for OSAP v1.3. Run from the repository root: python tests/validate_v13.py  (needs jsonschema and PyYAML)

It proves that the contracts fit together. It can't prove how a control plane behaves, see outcome-v1.3.md."""
from __future__ import annotations

import json
import pathlib
import re

import yaml
from jsonschema import Draft202012Validator

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOOLS = {"osap_list_open_operations": "list", "osap_get_operation_status": "status", "osap_submit_execution_evidence": "evidence"}


def text(path: str) -> str:
    return (ROOT / path).read_text("utf-8")


def load(path: str):
    return json.loads(text(path))


STATUS = load("schemas/operation-status.schema.json")
ERROR = load("schemas/outcome-error.schema.json")
SPEC = text("spec/OSAP-v1.3.md")
EXAMPLES = [json.loads(block) for block in re.findall(r"~~~json\n(.*?)\n~~~", SPEC, re.S)]
OPEN = {**EXAMPLES[1]}
SETTLED = {**OPEN, "execution_outcome": "confirmed_applied", "hold_active": False, "revision": 4}


def without(value: dict, *names: str) -> dict:
    return {k: v for k, v in value.items() if k not in names}


GOOD = [
    OPEN, SETTLED, {**SETTLED, "execution_outcome": "confirmed_not_applied"}, {**OPEN, "attempt_ids": []}, without(OPEN, "poll_after_seconds"),
    {**OPEN, "risk_acceptance": "accepted"}, {**SETTLED, "risk_acceptance": "consumed"}, {**OPEN, "actuation_id": "act_02", "parent_actuation_id": "act_01"},
    *({**OPEN, "execution_outcome": o} for o in ("provider_pending", "partially_applied", "conflicting_evidence", "probable_match")),
    {**OPEN, "execution_outcome": "probable_match", "hold_active": False, "disposition": "presumed_fulfilled"},
    {**OPEN, "capabilities": {**OPEN["capabilities"], "refuses_repeat": True, "remembers_for_seconds": 86400}, "receipt_ref": "receipt_01"},
]
BAD = [
    {}, *(without(OPEN, name) for name in STATUS["required"]),
    *({**OPEN, "execution_outcome": o, "hold_active": False} for o in ("unknown", "provider_pending", "partially_applied", "conflicting_evidence", "probable_match")),
    {**OPEN, "execution_outcome": "failed"}, {**OPEN, "execution_outcome": "success"}, {**OPEN, "profile": "osap.outcome.v2"},
    {**OPEN, "execution_outcome": "probable_match", "disposition": "presumed_fulfilled"}, {**SETTLED, "disposition": "presumed_fulfilled"},
    {**OPEN, "execution_outcome": "provider_pending", "risk_acceptance": "accepted"}, {**SETTLED, "risk_acceptance": "accepted"}, {**OPEN, "risk_acceptance": "approved"},
    {**OPEN, "revision": 0}, {**OPEN, "revision": "3"}, {**OPEN, "revision": True}, {**OPEN, "evidence_version": -1}, {**OPEN, "hold_active": "true"}, {**OPEN, "poll_after_seconds": 0},
    {**OPEN, "attempt_ids": ["try_01", "try_01"]}, {**OPEN, "attempt_ids": "try_01"}, {**OPEN, "actuation_id": "has a space"}, {**OPEN, "actuation_id": ""},
    {**OPEN, "provider_key": "x"}, {**OPEN, "may_retry": True}, {**OPEN, "capabilities": {"find": True}}, {**OPEN, "capabilities": {**OPEN["capabilities"], "idempotency_key": "x"}},
    {**OPEN, "capabilities": {**OPEN["capabilities"], "remembers_for_seconds": 0}},
]
PAGE = {"profile": "osap.outcome.v1", "operations": [OPEN, {**OPEN, "actuation_id": "act_02"}]}
GOOD_PAGES = [PAGE, {**PAGE, "operations": []}, {**PAGE, "next_cursor": "opaque"}]
BAD_PAGES = [{}, {"operations": []}, {"profile": "osap.outcome.v1"}, {**PAGE, "operations": None}, {**PAGE, "next_cursor": ""}, {**PAGE, "next_cursor": None}, {**PAGE, "operations": [{}]},
             {**PAGE, "operations": [OPEN] * 101}, {**PAGE, "total": 0}]
GOOD_ERRORS = [{"code": "OPERATION_HELD", "message": "Wait."}, {"code": "A_CODE_FROM_LATER", "message": ""}, {"code": "OUTCOME_RATE_LIMITED", "message": "Later.", "retry_after_seconds": 30}]
BAD_ERRORS = [{}, {"code": "OPERATION_HELD"}, {"code": "not a code", "message": "x"}, {"code": "OPERATION_HELD", "message": "x", "operation": OPEN}, {"code": "OPERATION_HELD", "message": "x", "retry_after_seconds": 0}]


def part(name: str) -> Draft202012Validator:
    return Draft202012Validator({"$schema": STATUS["$schema"], "$id": STATUS["$id"] + "-" + name, "$ref": STATUS["$id"] + f"#/$defs/{name}"}, registry=REGISTRY)


def registry():
    from referencing import Registry, Resource
    return Registry().with_resource(STATUS["$id"], Resource.from_contents(STATUS))


REGISTRY = registry()


def main() -> None:
    for schema in (STATUS, ERROR):
        Draft202012Validator.check_schema(schema)
    status, page, receipt, error = Draft202012Validator(STATUS, registry=REGISTRY), part("page"), part("evidence_acknowledgment"), Draft202012Validator(ERROR)
    for what, check, good, bad in (("status", status, GOOD, BAD), ("page", page, GOOD_PAGES, BAD_PAGES), ("error", error, GOOD_ERRORS, BAD_ERRORS)):
        for value in good:
            assert check.is_valid(value), f"A right {what} was refused: {value}: {[e.message for e in check.iter_errors(value)]}"
        for value in bad:
            assert not check.is_valid(value), f"A wrong {what} was accepted: {value}"

    # Nothing of v1.2 changed.
    old, new = ({t["name"]: t for t in load(f"spec/mcp-tools-v1.{v}.json")["tools"]} for v in (2, 3))
    assert set(new) == set(old) | set(TOOLS), f"v1.3 must have every v1.2 tool and the three for outcomes, got {sorted(new)}"
    assert all(new[n] == old[n] for n in old), "v1.3 changed a v1.2 tool"
    was, now = (yaml.safe_load(text(f"spec/openapi-v1.{v}.yaml")) for v in (2, 3))
    paths = {f"/osap/v1/{{tenant_id}}/operations/{suffix}": tool for tool, suffix in TOOLS.items()}
    assert set(now["paths"]) == set(was["paths"]) | set(paths), "v1.3 has other paths than v1.2 and the three for outcomes"
    assert all(now["paths"][p] == was["paths"][p] for p in was["paths"]) and all(now[k] == was[k] for k in ("servers", "security", "components")), "v1.3 changed a part of the v1.2 API"

    # REST and MCP take the same objects, and every reference leads somewhere.
    for path, tool in paths.items():
        body = now["paths"][path]["post"]["requestBody"]["content"]["application/json"]["schema"]
        assert body == new[tool]["inputSchema"], f"{path} and {tool} take different objects"
        Draft202012Validator.check_schema(body)
    for ref in re.findall(r'\$ref: "([^"]+)"', text("spec/openapi-v1.3.yaml")):
        file, _, inside = ref.partition("#")
        found = json.loads((ROOT / "spec" / file).read_text("utf-8"))
        for key in filter(None, inside.split("/")):
            found = found[key]
    for name in re.findall(r"\]\((?!https?:)([^)#]+)", SPEC):
        assert (ROOT / "spec" / name).is_file(), f"OSAP-v1.3.md links to {name}, which does not exist"

    # The examples follow the contracts, and tell one story.
    assert Draft202012Validator(new["osap_get_operation_status"]["inputSchema"]).is_valid(EXAMPLES[0]) and status.is_valid(EXAMPLES[1]), "The example in OSAP-v1.3.md is wrong"
    revision, answers = {}, {"osap_list_open_operations": page, "osap_get_operation_status": status, "osap_submit_execution_evidence": receipt}
    proposal = Draft202012Validator(load("schemas/action-proposal.schema.json"))
    for step in load("examples/v1.3/refund.json")["steps"]:
        tool, answer = step["tool"], step["response"]
        ask = proposal if tool == "osap_propose_action" else Draft202012Validator(new[tool]["inputSchema"])
        assert ask.is_valid(step["request"]), f"refund.json: wrong request for {tool}: {[e.message for e in ask.iter_errors(step['request'])]}"
        check = error if step["http_status"] >= 400 else answers.get(tool)
        assert check is None or check.is_valid(answer), f"refund.json: wrong answer of {tool}: {[e.message for e in check.iter_errors(answer)]}"
        for seen in answer.get("operations", [answer] if "revision" in answer else []):
            before = revision.setdefault(seen["actuation_id"], seen)
            assert seen["revision"] > before["revision"] or seen == before, "refund.json: a revision went back or changed its content"
            revision[seen["actuation_id"]] = seen

    # Every code of section 6 is a possible code, and the same words stand in the contracts.
    codes = re.findall(r"^\| \d{3} \| `([A-Z_]+)`", SPEC, re.M)
    assert len(codes) == 9 and set(codes) == set(ERROR["properties"]["code"]["examples"]), f"Section 6 and the error schema name different codes: {codes}"
    print(f"Validated OSAP v1.3: {len(GOOD)} right and {len(BAD)} wrong statuses, {len(new)} MCP tools, {len(now['paths'])} API paths, and the example.")


if __name__ == "__main__":
    main()
