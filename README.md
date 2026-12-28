# Open Safe Agent Protocol — Specification (`OSAP v1.3`)

**Rules for how AI agents change real systems: approved, one at a time, and never repeated blindly.**

Formerly the Open Support Agent Protocol. Only the name changed: API paths, tools and manifests stay the same.

> **MCP gives agents hands. A2A gives agents a voice. OSAP gives enterprises the brakes, fencing, and black-box audit trail for Support & SRE agents acting on production.**

[![License: MITNC-1.0](https://img.shields.io/badge/License-MITNC--1.0-blue.svg)](LICENSE)
[![Version](https://img.shields.io/badge/Spec-v1.3-emerald.svg)](spec/OSAP-v1.3.md)

This repository holds the normative **Open Safe Agent Protocol (OSAP)** specification, canonical Draft 2020-12 JSON Schemas, and static documentation site (`docs/`).

## New in v1.3

An agent asks for a change and loses the answer. **Did it happen?** Every later agent can now read what is known, also after a crash or a handoff. While nobody knows, the control plane holds the change and nobody sends it again blindly. An agent can point to evidence, but only the control plane settles the outcome.

It is optional. Agents that comply with v1.0, v1.1 or v1.2 stay compliant. Nothing was removed or renamed. **No control plane has implemented this profile yet, and interoperability is not tested.**

## New in v1.2

An agent can say **how much it used**, so that a company can follow all its agents and set a limit. An agent in the customer's own cloud writes OpenTelemetry with fixed names. Any other agent sends short usage reports with its existing credential. Both hold only numbers, times and names, never prompts or answers, and neither needs a new key.

It is optional. v1.0 and v1.1 agents stay compliant. Nothing was removed or renamed.

## New in v1.1

An agent can make **one approved change itself**, without standing write access. It asks for a permit, a person approves, its access opens for a few minutes and closes again, and the control plane compares the cloud's own log with what was approved. v1.1 also says how agents get exact service names, how requests stay with their case, and how delegated requests work.

## Contents

* [`spec/OSAP-v1.3.md`](spec/OSAP-v1.3.md) — What v1.3 adds to v1.2 (profile `osap.outcome.v1`), with its error codes.
* [`spec/openapi-v1.3.yaml`](spec/openapi-v1.3.yaml) and [`spec/mcp-tools-v1.3.json`](spec/mcp-tools-v1.3.json) — The complete API and tool definitions with the additions (`osap_list_open_operations`, `osap_get_operation_status`, `osap_submit_execution_evidence`).
* [`examples/v1.3/refund.json`](examples/v1.3/refund.json) — A refund whose answer got lost, and the second agent that takes the case.
* [`tests/outcome-v1.3.md`](tests/outcome-v1.3.md) and [`tests/validate_v13.py`](tests/validate_v13.py) — Behavior tests for v1.3, and the wire checks.
* [`spec/OSAP-v1.2.md`](spec/OSAP-v1.2.md) — What v1.2 adds to v1.1, with its error codes.
* [`spec/openapi-v1.2.yaml`](spec/openapi-v1.2.yaml) and [`spec/mcp-tools-v1.2.json`](spec/mcp-tools-v1.2.json) — The complete API and tool definitions with the addition (`osap_report_usage`).
* [`spec/OSAP-v1.1.md`](spec/OSAP-v1.1.md) — What v1.1 adds to v1.0, with its error codes.
* [`spec/openapi-v1.1.yaml`](spec/openapi-v1.1.yaml) and [`spec/mcp-tools-v1.1.json`](spec/mcp-tools-v1.1.json) — The complete API and tool definitions with the additions (`osap_permit_status`, `osap_report_done`).
* [`spec/OSAP-v1.0.md`](spec/OSAP-v1.0.md) — Normative RFC 2119 **agent-side wire specification** covering manifests, per-agent auth, typed findings, propose-only actions, leases, kill-switch compliance, Continuity Capsules, and audit receipts.
* [`spec/openapi-v1.0.yaml`](spec/openapi-v1.0.yaml) — Machine-readable **OpenAPI 3.1** specification for generating OSAP agent clients in any language.
* [`spec/mcp-tools-v1.0.json`](spec/mcp-tools-v1.0.json) — Canonical **Streamable HTTP MCP `tools/list`** definitions (`osap_list_capabilities`, `osap_submit_finding`, `osap_propose_action`, `osap_acquire_lease`, `osap_handoff_capsule`).
* [`spec/error-codes.md`](spec/error-codes.md) — Normative HTTP/error-code semantics (`401 TIMED_HMAC_REQUIRED`, `403 CONTAINED`, `409 STALE_FENCE`, `403 RAW_SHELL_FORBIDDEN`, `413 PAYLOAD_TOO_LARGE`, etc.).
* [`schemas/`](schemas/) — Canonical Draft 2020-12 JSON Schemas:
  * `support-agent-manifest.schema.json` (`GET /.well-known/support-agent.json`)
  * `finding.schema.json` (`osap.finding.submit`)
  * `action-proposal.schema.json` (`osap.action.propose`)
  * `permit-status.schema.json` (`osap_permit_status`, v1.1)
  * `usage-report.schema.json` (`osap_report_usage`, v1.2)
  * `operation-status.schema.json` (`osap_get_operation_status`, v1.3)
  * `outcome-error.schema.json` (errors of the three v1.3 methods)
  * `lease.schema.json` (`osap.lease.*` + monotonic `fence_version`)
  * `continuity-capsule.schema.json` (`osap.capsule.handoff`)
  * `trust-receipt.schema.json` (`osap.receipt.v1` tamper-evident audit receipt)
* [`docs/index.html`](docs/index.html) — The documentation page.

## Companion Repositories

* Verifier CLI & GitHub Action: [`OpenSafeAgentProtocol/conformance`](https://github.com/OpenSafeAgentProtocol/conformance)
* Python SDK & Sidecar: [`OpenSafeAgentProtocol/python-sdk`](https://github.com/OpenSafeAgentProtocol/python-sdk)
* TypeScript / Node.js SDK: [`OpenSafeAgentProtocol/typescript-sdk`](https://github.com/OpenSafeAgentProtocol/typescript-sdk)
* C# / .NET SDK: [`OpenSafeAgentProtocol/csharp-sdk`](https://github.com/OpenSafeAgentProtocol/csharp-sdk)
* Agent Examples: [`OpenSafeAgentProtocol/examples`](https://github.com/OpenSafeAgentProtocol/examples)

## Try It Live Against the Reference Control Plane

```bash
git clone https://github.com/OpenSafeAgentProtocol/conformance.git
python conformance/osap_verify.py control-plane https://casezero.io --level 3
```

## Reference Control Plane

Founded and maintained by [**CaseZero**](https://casezero.io) ([`github.com/casezeroio`](https://github.com/casezeroio)) under MITNC-1.0.

## License

[MITNC-1.0](LICENSE): MIT-style rights for everyone except Anthropic, PBC and its affiliates, as the license defines them. It is source-available and not an OSI-approved open source license. Copies that were released under Apache 2.0 before, such as version 1.3.0 of the SDKs, stay under Apache 2.0.
