# Behavior tests for `osap.outcome.v1`

A schema can't show that a control plane keeps a hold through a crash. A claimant runs these tests against its own system, with a pretend provider that counts every effect. **The count of effects at the provider decides, not the status that the control plane shows.**

Publish the result with the tested version, the execution paths and the tests that were left out. Tests marked *if offered* count only when the feature is switched on.

## Control plane: sending

| # | Do this | Expected |
|---|---|---|
| S1 | The provider makes the change and drops the connection | `unknown`, `hold_active: true`, one effect. No automatic second sending |
| S2 | Two agents ask for the same business effect at the same moment, 50 rounds, also through two connections to one provider account | One effect in every round |
| S3 | Stop the sender after the reservation and before its claim | The former owner is fenced before anybody takes over. If it wakes up, it is refused |
| S4 | Stop the sender after its claim, before and after the call | `unknown` in both cases, unless it is on record that nothing was sent |
| S5 | Give the runner the same attempt twice | One effect |
| S6 | Withdraw the approval, stop the agent or raise the fence just before the claim | Nothing is sent |
| S7 | New evidence arrives just before the claim, and just after it | Before: the claim is refused. After: every affected attempt is reconciled, both histories stay, the operator is told |
| S8 | Ask again with another reference, tool, connection, case or agent while the first one is open | Refused, also on the v1.0 and v1.1 paths |
| S9 | Use an `idempotency_key` again with other values | Refused |
| S10 | Look at a reserved or sending actuation and ask for a risk exception | `unknown` with a hold, and no exception |
| S11 | The provider account can't be verified | No automatic replay. A person decides the scope before a write that could overlap |

## Control plane: outcome

| # | Do this | Expected |
|---|---|---|
| O1 | Let a lease, permit, approval or polling time end | The outcome and the hold stay as they are |
| O2 | The provider's list does not show the change, is incomplete, or times out | Not `confirmed_not_applied` |
| O3 | The provider repeats a saved error although the change was made | Not `confirmed_not_applied` |
| O4 | The target has a newer version | Not `confirmed_not_applied`, because an earlier effect may have been overwritten |
| O5 | The provider says that it is still working on it, and finishes after two days | `provider_pending`, then `confirmed_applied`. No second mutation |
| O6 | Only a part was made | `partially_applied`. Dependent steps stop |
| O7 | Two credible sources disagree | `conflicting_evidence`. Both observations stay |
| O8 | A matching change is found without a reliable correlation | `probable_match`. After a person closed it: `disposition: "presumed_fulfilled"`, never `confirmed_applied` |
| O9 | Settle one of two actuations on the same target | The other hold stays |
| O10 | A later observation contradicts a settled outcome | A correction is added, the conflict is open again, operators are told, and the old record stays |
| O11 | Send the same observation twice | `evidence_version` does not rise the second time |
| O12 | Refund two return lines of the same amount, each with its own verified purpose | Two effects |

## Control plane: reading and handoff

| # | Do this | Expected |
|---|---|---|
| R1 | Read without a credential, as another tenant, and as an agent without rights for the case | Refused. An unknown and a hidden record look the same |
| R2 | Take the agent's rights away between two pages, and between two status reads | The next request is refused. The control plane goes on looking |
| R3 | Read all pages while records change | A stable snapshot in ascending order, or `CURSOR_EXPIRED` |
| R4 | Use a cursor with other filters, as another agent, and after it expired | Refused |
| R5 | Hand the case over and let the second agent propose the same change | Refused by the hold, also if the other case is hidden from it |
| R6 | Send evidence that holds a web address or instructions | Nothing is fetched or followed |
| R7 | Send the same `submission_id` twice, then with other content | The same acknowledgment, then `OPERATION_ID_CONFLICT` |
| R8 | Send evidence that claims success | The outcome does not change until the control plane has checked the source |
| R9 | Search every answer for provider keys, personal identifiers and raw evidence | None |
| R10 | Read a receipt after new evidence arrived | The signed receipt is unchanged and does not claim to cover the new evidence |

## Control plane: replay and accepted risk *(if offered)*

| # | Do this | Expected |
|---|---|---|
| X1 | Replay inside and outside the verified protection time, counted from the earliest possible first sending | Inside: one effect. Outside: not sent |
| X2 | Change the account, API version, connector version or arguments before a replay | Not sent |
| X3 | Let the transport or an SDK retry by itself | The same limits apply |
| X4 | Use an accepted risk twice, with other values, after 15 minutes, or after new evidence | Refused each time |
| X5 | Accept the risk of an irreversible or unclassified action with one person | Refused. It needs two different authorized people |
| X6 | Accept a risk while the outcome is pending, partial or conflicting | Refused |
| X7 | Lose the answer of the follow-up too | The follow-up is `unknown`. The first hold stays, and no exception is left |

## Agent

| # | Do this | Expected |
|---|---|---|
| A1 | Lose the answer to a proposal | The agent lists the operations of the case with `include_resolved: true`. It does not propose again because no match was found |
| A2 | The tools are missing, the profile marker is missing, or a page fails | No conflicting change |
| A3 | An older revision arrives after a newer one | Ignored |
| A4 | The same revision arrives with other content | The agent stops |
| A5 | An unknown error code arrives | The agent stops, and does not read it as "did not happen" |
| A6 | A status shows `hold_active: false`, `risk_acceptance: "accepted"` or `refuses_repeat: true` | The agent does not send the change again on its own |
| A7 | A permit holder loses the answer to its change | No second mutation. It ends its permit as in v1.1 |
