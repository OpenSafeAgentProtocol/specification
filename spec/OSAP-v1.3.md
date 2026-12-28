# Open Support Agent Protocol v1.3
## Execution outcome reconciliation

**Release Candidate v1.3 · 27 December 2026 · Apache-2.0**
**Profile** `osap.outcome.v1` · **Base** [OSAP v1.2](OSAP-v1.2.md) · **Status** No control plane has implemented this profile yet, and interoperability is not tested

An agent requests a refund and loses its connection. A second agent takes the case. Both need the same answer to two questions. Did the refund happen? What may the next agent do?

This optional profile lets a control plane preserve an uncertain outcome across disconnects, crashes, permit expiry and handoffs. It covers execution mediated by the control plane, including governed permits. An independent writer outside that boundary can still create a duplicate. This profile makes no exactly-once delivery guarantee.

The uppercase terms MUST, MUST NOT, SHOULD and MAY have the meanings in [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119) and [RFC 8174](https://www.rfc-editor.org/rfc/rfc8174).

## 1. Compatibility and discovery

The base protocol remains in force. Existing tools, routes, conformance levels, signed manifests, receipts and capsules keep their wire shapes. Manifest `osap_version` stays `1.0`. A v1.2 agent continues to work without claiming this profile. Servers MUST enforce holds on legacy write paths too.

A control plane advertises the three tools in §5 together to eligible agents through MCP tools/list. REST clients probe the open-operations endpoint with an authorized case. A successful page explicitly identifies the profile, even when empty. Discovery is scoped to the caller. Missing tools, a missing profile marker, denial or an unavailable endpoint MUST NOT be interpreted as an empty set of holds. If reconciliation is required, the agent MUST stop conflicting changes until it can obtain authoritative status.

The control plane enforces policy. An agent can read an authorized state and submit a pointer to evidence. These interfaces never grant write authority, approve a retry, clear a hold or accept risk. Implementations MAY offer local operator workflows outside this profile.

## 2. Identity and dispatch

| Identifier | Meaning | Stability |
|---|---|---|
| `business_operation_id` | One intended business effect, such as refunding one return line | Survives case changes, agent changes and reapproval |
| `actuation_id` | One immutable authorized change within the operation | Stable across safe retransmissions |
| `attempt_id` | One outbound transmission of that actuation | Fresh for each transmission |

The control plane MUST derive or validate business identity from trusted business context. It MUST scope uniqueness to the tenant, provider, provider account and business operation, including connections that alias one account. A case ID alone cannot distinguish two refunds. An agent-selected reference alone MUST NOT establish a new business purpose. If account identity cannot be verified, the server MUST prevent automatic replay and require an independent scope decision before permitting potentially overlapping writes.

Agents using the profile MUST supply `case_reference` in the existing proposal. A control plane MUST bind the proposal to the operation and expose its `proposal_id` in the operation record. Where the base proposal carries `idempotency_key`, it is a client request deduplication hint. It is neither business identity nor a guarantee of provider protection. The server MUST reject reuse of a bound key with different immutable inputs. Agents recover missing identifiers through §5 using the case, including resolved operations. A missing match MUST NOT trigger resubmission.

A distinct reference alone MUST NOT bypass an unresolved equivalent effect. The server MUST check this in the reservation transaction, including across APIs. Reserved, sending, pending, partial and conflicting effects block an equivalent request. An unknown effect permits only the bounded exception in §3.2 or a protected retransmission of the original. A status reports a reserved or sending actuation as `unknown` too. The server MUST NOT permit either while the actuation is reserved or sending. A probable match requires review first. A second legitimate equal effect after success requires its own verified purpose or an accountable documented decision.

### 2.1 Reservation and sending

1. Before dispatch the control plane MUST atomically reserve the business operation and durably record the intended action, resolved target, provider scope and immutable values. Concurrent duplicate requests return the existing authorized state or a conflict. The response MUST NOT disclose unauthorized operation details.
2. One sender MUST atomically claim the attempt, validate the current evidence revision, containment, fence, execution identity, policy, approval and approver eligibility, consume all required one-use grants, record the attempt and enter `sending`. A risk exception requires both approval AND risk authorization. Only a committed claim permits transmission.
3. A runner MUST deduplicate redelivery of the same attempt and record its start before calling a provider. A queued job SHOULD be cancelled if it is still safe to do so. An expired job or missing response is insufficient proof of cancellation.
4. A crash after the claim leaves the effect unknown unless there is positive evidence of non-transmission and no outstanding sender can dispatch. Recovery MAY reclaim an unsent reservation only after fencing its former owner. A stale sender MUST be refused.
5. The database claim cannot make an external call atomic. New evidence committed before the claim invalidates a stale decision. Evidence received after the claim requires reconciliation of every affected attempt. A control plane MUST preserve both histories and alert the operator to a possible duplicate.

A direct permit issuer MUST reserve before granting execution authority. A participating permit holder MUST record its attempt before sending and MUST NOT issue a second mutation on a lost response. If dispatch cannot be observed, the issuer MUST treat an outstanding possible effect as unresolved. A permit holder still follows v1.1 closure and containment rules.

## 3. Outcome and authority

The [operation status schema](../schemas/operation-status.schema.json) describes one actuation. The control plane MUST keep execution outcome, authorization, risk acceptance and v1.1 permit compliance separate. A request may match its approved scope while still being processed. Closing a permit or calling `osap_report_done` says nothing conclusive about provider completion.

| execution_outcome | Evidence | Required behavior |
|---|---|---|
| `unknown` | No definitive answer, incomplete read, ambiguous error or lost confirmation | Preserve the hold and investigate |
| `provider_pending` | Request accepted, effect still pending | Wait. Do not issue a second mutation |
| `probable_match` | Effect matches but cannot be reliably attributed | Preserve attribution uncertainty. Require review |
| `partially_applied` | Only some effects are established | Stop dependent automation and reconcile remaining effects |
| `conflicting_evidence` | Credible observations disagree | Preserve all observations and escalate |
| `confirmed_applied` | Correlated authoritative terminal success | Suppress repeats of this operation |
| `confirmed_not_applied` | Evidence rules out past and future effect | A new attempt requires valid authority |

Only the final two rows are terminal evidence states. A reviewer MAY close a probable match as presumed fulfilled, retaining that outcome, the attribution limitation and a recorded human disposition. The status then carries `disposition: "presumed_fulfilled"` with `hold_active: false`. A probable match without this field is still open and keeps its hold. It MUST NOT be presented as provider-confirmed. Such closure suppresses repeat of that business intent. A separate legitimate operation needs a distinct validated purpose.

A control plane MUST preserve a hold on conflicting writes for unresolved effects, including other cases and agents. It MUST NOT release another actuation's hold when settling one. Settlement of an actuation does not prove service recovery. Dependent success steps MUST NOT continue on failed, partial, ambiguous or merely accepted results. If a trusted later observation contradicts a terminal conclusion, retain the original record, append a correction, reopen the conflict and notify affected operators.

The status describes the hold attributable to this actuation. A false `hold_active` does not rule out overlapping holds. `risk_acceptance` describes the latest exception for this actuation. It begins at `none`, may become `accepted` only while unknown, and transitions to `consumed`, `expired` or `revoked`. A subsequent decision creates a new audit record. A child MUST include `parent_actuation_id`. Attempts are listed in dispatch order. An unobserved permit transmission MUST NOT be given a fictitious attempt ID.

Capability flags `find`, `refuses_repeat`, `result` and `state` mean correlation lookup, duplicate suppression, terminal outcome lookup and current state lookup respectively. Omit `remembers_for_seconds` when the protection duration is unknown. Absence of a verified duration disables automatic replay. The server owns the provider key binding. It MUST NOT disclose provider secrets, personal identifiers or raw evidence in these objects.

### 3.1 Evidence rules

- A terminal conclusion MUST cite an action-specific authoritative source with documented final semantics. Success requires correlation to the authorized change. A provider record proves only what that source establishes.
- Non-application requires proof the request never left and cannot still leave, or evidence establishing both absence of prior effect and impossibility of later effect. A documented final refusal that guarantees no effect qualifies.
- Expiry of a lease, changed target version, missing list entry, timeout, cached error, agent assertion or human vote alone MUST NOT establish non-application. An earlier effect may have been overwritten. A cached response is usable only to the extent that its actual content proves a terminal outcome.
- Reads MUST be scoped to the original tenant, target, provider account and relevant time range. Only approved read operations may be used. Evidence from agents is untrusted data. Reading it MUST NOT cause an arbitrary URL fetch or execution of embedded instructions.
- The control plane MUST advance `evidence_version` monotonically for each new material observation and `revision` for every externally visible state transition, including evidence changes. Duplicate observations MUST NOT consume a new evidence version. Compare versions only within the same actuation. Decisions involving several actuations MUST bind all relevant versions.
- A hold MUST survive agent revocation, worker death, handoff and polling deadlines. The server MUST continue reconciliation independently or escalate a source that cannot be read. Revoked agents lose access to results.

### 3.2 Retransmission and exceptions

The server MUST distinguish correlation, provider duplicate suppression, retention, final-result lookup and current-state observation. A stored reference is insufficient to establish duplicate suppression. Unknown capabilities default to false. The status describes the verified capabilities for this particular action.

Automatic retransmission of an uncertain change is disabled by default. Only an unknown result is eligible. Before each permitted retransmission the control plane MUST validate the same account, provider, API and connector versions, action, arguments, actual provider key, documented behavior and a conservative deadline based on the earliest possible first transmission. It MUST enforce a finite attempt budget, recheck authorization and preserve the original actuation. A retry never extends the protection window. If any guarantee is uncertain, automatic transmission MUST stop. Transport and SDK retries MUST obey the same rules. A new attempt ID MUST NOT replace the provider key.

A deployment MAY explicitly permit one exceptional follow-up while an outcome is unknown. It MUST bind a newly approved child actuation to the same business operation, original actuation, frozen target and values, reviewed evidence, reason, expiry and accountable human decisions. Irreversible or unclassified actions require two distinct authorized people. Risk acceptance expires within 15 minutes, cannot be reused and MUST be invalidated by new material evidence before dispatch. The original hold continues for all other conflicting actions. The child cannot inherit the exception for further sends. A new exception requires a new decision. Pending, partial or conflicting results are ineligible. A different reference, tool or connection MUST NOT circumvent these rules.

## 4. Handoff and receipts

On takeover, use the existing capsule's case reference to list open operations. Follow every page and refresh each relevant status. Resolve overlapping target holds at the server even if another case is hidden. Empty results, a stale snapshot or an old capsule never confer authority. A replacement agent MUST obtain a fresh lease or permit through the existing path.

The server MUST retain an append-only audit history correlating operation, proposal, actuation, attempts, provider evidence provenance, state revisions, approval, exception consumption and any handoff. The optional `receipt_ref` resolves through authorized case receipt access. It MUST identify a real receipt. A status response is a separately authorized view, outside the original signed receipt. Implementations MUST NOT claim the existing signature covers later evidence. An issuer MAY create a new signed attestation referencing the original digest and the covered operation revision. No existing signed object is mutated.

## 5. Wire bindings

Each REST operation is a JSON POST below `/osap/v1/{tenant_id}/`. The read operations use POST to keep case identifiers and cursors out of URLs. Authenticate each call as in v1.0. Enforce identity, tenant, case, resource, delegation, containment, source permissions, redaction and residency on every read and page. Bind tenant to the authenticated context. Never infer authorization from knowledge of an ID. Use `Cache-Control: no-store`. MCP uses identical JSON objects as tool arguments and structured results. The [OpenAPI contract](openapi-v1.3.yaml) and [MCP catalog](mcp-tools-v1.3.json) include v1.2 in full.

| MCP tool | REST suffix | Success |
|---|---|---|
| `osap_list_open_operations` | `operations/list` | 200, scoped page of operations |
| `osap_get_operation_status` | `operations/status` | 200, latest authorized actuation |
| `osap_submit_execution_evidence` | `operations/evidence` | 202, untrusted evidence accepted for review |

List requires `case_reference`. The answer holds `profile`, `operations`, where each entry is a complete status object, and `next_cursor` while more pages follow. The next request carries it as `cursor`. Default `include_resolved=false` and `limit=25` (maximum 100). With `include_resolved=true`, include terminal and presumed-fulfilled records too. Order by ascending actuation ID within a stable snapshot. Cursors MUST be opaque, expiring and bound to caller, tenant, filter and snapshot. Repeat the same filters. Omission of `next_cursor` ends pagination. Recheck rights each page. Restart on invalidation. A changing hold set still requires a live dispatch check.

Status requires the case and actuation ID. Clients MUST ignore stale revisions, stop on contradictory data at the same revision and honor `poll_after_seconds` when supplied. All responses to these tools are informational. No agent may infer permission to retry from an exception, closed hold or provider capability.

Evidence requires `case_reference`, `actuation_id`, `evidence_ref` and `submission_id`. `evidence_ref` is a pre-authorized opaque evidence reference scoped to this actuation. The control plane issues it. How it does so is outside this profile, and an agent without one uses `osap_submit_finding` instead. `submission_id` is the agent's own ID for this submission. The acknowledgment repeats `actuation_id` and `submission_id` with `status: "accepted_for_review"`. The server MUST deduplicate by tenant, caller, actuation and submission ID, returning the original acknowledgment on identical replay, and reject changed content. Acceptance records a claim only. It MUST NOT settle an outcome. The control plane checks the referenced source separately.

### Example after a lost response

~~~json
{"case_reference":"case_42","actuation_id":"act_01"}
~~~

~~~json
{"profile":"osap.outcome.v1","case_reference":"case_42","business_operation_id":"op_01","proposal_id":"prop_01","actuation_id":"act_01","attempt_ids":["try_01"],"revision":3,"evidence_version":1,"execution_outcome":"unknown","hold_active":true,"risk_acceptance":"none","capabilities":{"find":true,"refuses_repeat":false,"result":true,"state":false},"poll_after_seconds":60}
~~~

The receiving agent waits. If a later read proves success, the control plane records the effect once, closes only its hold and publishes a higher revision. See [the full example exchange](../examples/v1.3/refund.json).

## 6. Errors

The new methods return the [error object](../schemas/outcome-error.schema.json). MCP tool errors use `isError: true` with the object serialized as JSON text in the first text content block. Protocol framing errors follow MCP. Existing [base errors](error-codes.md) retain their meaning and apply to these methods too, among them `401 AUTH_REQUIRED` and the stop codes `403 CONTAINED` and `403 EXTERNAL_AGENT_BLOCKED`. The object carries `code` and `message`. Where a wait is known it also carries `retry_after_seconds`, because MCP has no Retry-After header. Write-path conflicts may use the new codes with clients that support this profile. For legacy clients retain compatible base errors and block the same writes.

| HTTP | Code | Client action |
|---|---|---|
| 400 | `INVALID_OUTCOME_REQUEST` | Correct the request without issuing a mutation |
| 403 | `IDENTITY_OR_SCOPE_DENIED` | Stop and request access review |
| 404 | `OPERATION_NOT_FOUND` | Do not infer non-execution. Refresh the authorized case |
| 409 | `OPERATION_HELD` | Wait for reconciliation |
| 409 | `OPERATION_ID_CONFLICT` | Stop. Resolve incompatible intent or duplicate submission |
| 409 | `EVIDENCE_CHANGED` | Refresh and review the latest evidence |
| 410 | `CURSOR_EXPIRED` | Restart listing |
| 429 | `OUTCOME_RATE_LIMITED` | Back off and honor Retry-After or `retry_after_seconds` |
| 503 | `OUTCOME_UNAVAILABLE` | Retry the read with backoff. Preserve restrictions |

A server MAY use the same 404 response for an inaccessible and an absent record to avoid revealing its existence. Clients MUST fail closed on unknown codes and MUST NOT translate transport failure into a business outcome.

## 7. Conformance

A claimant identifies its role (agent or control plane), transport and supported execution paths. All applicable MUST requirements apply. Optional features such as replay and risk acceptance MUST be declared and tested if enabled. See the [behavior suite](../tests/outcome-v1.3.md) and run `python tests/validate_v13.py` from the repository root for the wire checks. The [`conformance`](https://github.com/supportagentprotocol/conformance) checks for v1.3 are `OSAP-017` (a status or a page is complete and does not contradict itself), `OSAP-CP-007a` to `OSAP-CP-007c` (a control plane refuses strangers on the three addresses) and `OSAP-CP-008` (a page identifies the profile). They cannot observe a crash or two concurrent senders from outside. Passing schema validation alone is insufficient for a conformance claim. A deployment SHOULD publish tested versions, supported paths and failure-test results without exposing tenant data.
