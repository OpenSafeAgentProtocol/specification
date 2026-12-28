# Open Support Agent Protocol (OSAP) — Specification v1.2

**Status:** Release Candidate v1.2  
**License:** Apache 2.0  
**Newer:** [v1.3](OSAP-v1.3.md) adds how agents read whether a change happened. Everything here stays valid.  
**Normative Language:** The key words `MUST`, `MUST NOT`, `REQUIRED`, `SHOULD`, and `MAY` are to be interpreted as described in RFC 2119.

v1.2 is everything in [v1.1](OSAP-v1.1.md) plus the sections below. Nothing in v1.0 or v1.1 changes: an agent that complies with v1.1 also complies with v1.2. Paths stay under `/osap/v1/`, and manifests keep `osap_version: "1.0"`.

| New in v1.2 | For whom |
|---|---|
| [1. Saying how much the agent used](#1-saying-how-much-the-agent-used) | Optional. Binding for every agent that says it reports its use |
| [2. Way A: telemetry](#2-way-a-telemetry) | Agents that run in the customer's own cloud |
| [3. Way B: usage reports](#3-way-b-usage-reports) | Agents that run at their vendor, or that send no telemetry |
| [4. Limits](#4-limits) | Every agent that is started by a control plane |
| [5. New error codes](#5-new-error-codes) | Every agent that sends usage reports |

---

## 1. Saying how much the agent used

A company that runs several agents wants to know what each one uses, and to set a limit. There are two ways. Neither needs a new key.

| | Way A: telemetry | Way B: usage reports |
|---|---|---|
| The agent runs | In the customer's cloud | Anywhere |
| The agent sends | OpenTelemetry, to the customer's own store | Records, to the control plane |
| Signs in with | What it already uses for telemetry | Its existing OSAP credential |
| Shown as | Measured | Reported by the agent |

- An agent **SHOULD** use way A where it can, because the customer can check these numbers.
- An agent **MAY** use both. The control plane **MUST NOT** add the two together. It uses the measured numbers.
- A control plane **MUST** show when nobody counts the use of an agent. It **MUST NOT** show that as zero.
- Neither way may carry a prompt, an answer, a case text or a customer's data. Only numbers, times and names of agents and models.

## 2. Way A: telemetry

The agent writes one OpenTelemetry span for each call to an AI model. The names follow the OpenTelemetry conventions for generative AI. These are still marked as in development, so OSAP fixes the names that it needs:

| Attribute | Needed | Meaning |
|---|---|---|
| `gen_ai.agent.name` | **MUST** | The name of the agent. It stays the same in every version and place, and no other agent of the customer has it |
| `gen_ai.operation.name` | **MUST** | The kind of call, for example `chat`. A span that covers a whole run of the agent uses `invoke_agent` |
| `gen_ai.response.model` or `gen_ai.request.model` | **MUST** | The model |
| `gen_ai.usage.input_tokens` | **MUST** | All input tokens, including those read from a cache |
| `gen_ai.usage.output_tokens` | **MUST** | All output tokens |
| `gen_ai.usage.cache_read.input_tokens` | **SHOULD**, if the model has a cache | The part of the input that was read from a cache |

- An agent that writes `invoke_agent` spans with a total **SHOULD** also write the single calls. A reader **MUST NOT** count both.
- An agent **MUST NOT** leave out calls by sampling. A sampled count is not a count.
- An agent **MUST** let the customer switch off prompts and answers in its telemetry, and they **SHOULD** be off by default.
- The vendor's documentation **SHOULD** say where the telemetry goes and which agent name it carries.

A control plane reads this with rights that the customer gives in the customer's own cloud. It **SHOULD** read only sums, and **MUST NOT** ask for a stored key.

## 3. Way B: usage reports

The agent calls the MCP tool `osap_report_usage` or `POST /osap/v1/{tenant_id}/usage`, with its own OSAP credential. Requests without one are refused with `403 OWN_KEY_NEEDED`, because the use counts for the limit of this one agent.

```json
{
  "records": [
    {"id": "call-7f3a", "at": "2026-01-31T09:30:00Z", "model": "example-model", "tokens_in": 5200, "tokens_out": 900, "tokens_cached": 4000},
    {"id": "job-1042", "at": "2026-01-31T09:41:00Z", "work_seconds": 640, "investigations": 1}
  ]
}
```

| Field | Needed | Meaning |
|---|---|---|
| `id` | **MUST** | The agent's own ID for this record, unique for this agent. Letters, digits and `. _ : / @ # -`, at most 200 |
| `at` | **SHOULD** | When it happened, with a time zone. Now, if left out |
| `model` | **MUST**, if tokens are sent | The model |
| `tokens_in`, `tokens_out` | One of the three kinds of use **MUST** be there | Tokens. `tokens_in` includes the cached part |
| `tokens_cached` | **MAY** | The part of `tokens_in` that was read from a cache |
| `work_seconds` | One of the three kinds | How long the agent worked, for agents that are billed by time |
| `investigations` | One of the three kinds | How many investigations it finished, for agents that are billed by investigation |

- A record counts once for each `id`, however often it arrives. After an error or a timeout the agent **SHOULD** send the same records again with the same IDs.
- Each use is in one record only. An agent that reports single model calls **MUST NOT** also report their sum.
- The agent **SHOULD** report within one hour, and **MUST** report within 24 hours. One request holds 1 to 500 records.
- Unknown fields are refused. This keeps prompts and answers out.
- The answer is `{"accepted": 2, "already_known": 0}`.
- The control plane **MUST** mark these numbers as reported by the agent, not as measured.

The request conforms to [`schemas/usage-report.schema.json`](../schemas/usage-report.schema.json). The MCP tool takes the same input and gives the same answer.

## 4. Limits

A customer **MAY** set a monthly limit on tokens, working time or investigations. The control plane checks it when it starts the agent.

- Over the limit, the control plane **SHOULD NOT** start the agent by itself. A person **MAY** decide to use it all the same, and the control plane **MUST** record who.
- A limit **MUST NOT** stop a takeover during an outage or a change that was already approved.
- If the use can't be read, the control plane **SHOULD** go on and **MUST** say that the limit can't be checked.
- An agent **MUST NOT** hold back or change its reports because a limit is near.

## 5. New error codes

| HTTP | Error Code | Meaning | Required Agent Behavior |
|---|---|---|---|
| `403` | `OWN_KEY_NEEDED` | The report was not signed in as this agent. | Sign in with the agent's own credential. **DO NOT** use a shared one. |
| `422` | `INVALID_USAGE` | A record is wrong or has an unknown field. No record of this request was saved. | Correct it and send all records again. **DO NOT** repeat the same request unchanged. |

## 6. Conformance

Both ways are optional at every level. The [`conformance`](https://github.com/supportagentprotocol/conformance) checks for v1.2 are `OSAP-016` (a usage report is complete, holds no unknown field and never counts tokens without a model), `OSAP-CP-006a` (a control plane refuses strangers on the usage address) and `OSAP-CP-006b` (it counts a record that arrives twice once).
