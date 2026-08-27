# Agent Task Proof Verifier

A GenLayer Intelligent Contract that evaluates whether an agent or contractor delivered work that matches an agreed scope, using live evidence and multi-LLM consensus.

## What it does

- Submitter provides a `case_id`, agreed `scope`, and proof URLs.
- The contract fetches evidence from up to 4 URLs, builds a structured review prompt, and runs it through validators.
- Validators reach consensus via the Equivalence Principle; stored verdicts are `SATISFIED`, `PARTIAL`, `NOT_SATISFIED`, or `UNCERTAIN`.
- Owners can pause/unpause and transfer ownership. Read methods expose case results and statistics.

## Why it matters

Agent-mediated work is growing fast, but trust is hard: did the agent actually deliver? This contract gives builders a reusable dispute primitive for agentic commerce, outsourcing, and automated QA without centralized oracles.

## Contract methods

| Method | Type | Description |
| --- | --- | --- |
| `verify_case(case_id, scope, proof_urls)` | write | Submit a case for verification |
| `get_case_verdict(case_id)` | view | Return stored verdict |
| `get_last_result()` | view | Return latest verdict payload |
| `get_total_verifications()` | view | Lifetime count |
| `pause()` / `unpause()` | write | Owner emergency controls |
| `transfer_ownership(new_owner)` | write | Change contract owner |

## How consensus is used

The contract uses `eq_principle_prompt_comparative` so validators can agree on the *meaning* of the evaluation, not exact wording. Live web evidence is fetched inside a non-deterministic block, then passed to validators' LLMs for judgment.

## Example usage

```python
from genlayer import *

verifier = AgentTaskProofVerifier.deploy()
verifier.verify_case(
    case_id="audit-001",
    scope="Evaluate whether the security audit covers OWASP Top 10, bypass vectors, and session management.",
    proof_urls=[
        "https://example.com/audit-report",
        "https://example.com/evidence"
    ]
)
verdict = verifier.get_case_verdict("audit-001")
```

## Limitations

- This is a standalone contract primitive, not a full application with frontend or escrow.
- Web fetch reliability depends on validator web access.
- Verdict quality depends on prompt clarity and available evidence.

## License

MIT
