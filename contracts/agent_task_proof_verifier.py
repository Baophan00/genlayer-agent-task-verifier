# { "Depends": "py-genlayer:test" }
"""
Intelligent Contract: Agent Task Proof Verifier
Difficulty: Intermediate
Purpose: Evaluate whether an agent delivered work that matches a submitted
contract scope using live evidence and multi-LLM consensus.
"""

from genlayer import *
import json
from dataclasses import dataclass


@allow_storage
@dataclass
class Requirement:
    description: str
    weight: int


@allow_storage
@dataclass
class Proof:
    url: str
    note: str


class AgentTaskProofVerifier(gl.Contract):
    """
    Verifies whether submitted agent output satisfies the agreed contract scope.

    Roles:
      - submitter: the agent or principal submitting output for verification
      - verifier: the counterparty or owner reviewing the output

    Verdicts:
      SATISFIED / PARTIAL / NOT_SATISFIED / UNCERTAIN
    """

    owner: str
    paused: bool
    total_verifications: int
    last_result: str

    requirements: TreeMap[str, Requirement]
    proofs: TreeMap[str, DynArray[Proof]]
    verdicts: TreeMap[str, str]
    metadata: TreeMap[str, str]

    def __init__(self):
        self.owner = gl.message.sender_address
        self.paused = False
        self.total_verifications = 0
        self.last_result = ""
        self.requirements = {}
        self.proofs = {}
        self.verdicts = {}
        self.metadata = {}

    @gl.public.view
    def get_last_result(self) -> str:
        return self.last_result

    @gl.public.view
    def get_total_verifications(self) -> int:
        return self.total_verifications

    @gl.public.view
    def is_paused(self) -> bool:
        return self.paused

    @gl.public.view
    def get_case_verdict(self, case_id: str) -> str:
        return self.verdicts.get(case_id, "")

    def _fetch_evidence(self, urls: list[str]) -> str:
        snippets: list[str] = []
        for url in urls[:4]:
            try:
                text = gl.nondet.web.render(url, mode="text")
                snippets.append(f"SOURCE: {url}\n{text[:3500]}")
            except Exception:
                snippets.append(f"SOURCE: {url}\n[UNAVAILABLE]")
        return "\n\n".join(snippets)

    def _build_verification_prompt(self, scope: str, evidence: str) -> str:
        req_text = "\n".join(
            f"- {desc} (weight={weight})"
            for desc, weight in [
                ("Covers all stated deliverables", 40),
                ("No fabricated or unsupported claims", 30),
                ("Matches agreed quality criteria", 20),
                ("Includes required artifacts or references", 10),
            ]
        )
        return f"""\
You are a precise technical reviewer for an agent-work verification system.

AGREED SCOPE:
{scope}

REQUIREMENTS:
{req_text}

EVIDENCE:
{evidence}

TASK:
Evaluate whether the evidence shows the work was delivered as agreed.
Judge only from the evidence above.
Respond ONLY with JSON:
{{
  "verdict": "SATISFIED" | "PARTIAL" | "NOT_SATISFIED" | "UNCERTAIN",
  "score": 0-100,
  "reasoning": "short factual explanation"
}}
Output JSON only. No markdown. No extra text.
"""

    def _normalize_verdict(self, raw: str) -> str:
        text = raw.strip().strip("```json").strip("```").strip()
        try:
            data = json.loads(text)
            return str(data.get("verdict", "UNCERTAIN")).strip().upper()
        except Exception:
            return "UNCERTAIN"

    @gl.public.write
    def verify_case(self, case_id: str, scope: str, proof_urls: list[str]) -> None:
        assert not self.paused, "Contract is paused"
        assert len(case_id) > 0, "case_id required"
        assert len(scope) > 20, "scope too short"
        assert len(proof_urls) >= 1, "at least one proof URL required"

        evidence = self._fetch_evidence(proof_urls)

        def evaluate() -> str:
            return gl.nondet.exec_prompt(self._build_verification_prompt(scope, evidence))

        raw = gl.eq_principle_prompt_comparative(
            evaluate,
            principle=(
                "The verdict must match the evidence and scope. "
                "Treat SATISFIED and NOT_SATISFIED as opposites. "
                "PARTIAL is acceptable only if most required items are present. "
                "UNCERTAIN is acceptable only when evidence is insufficient."
            ),
        )

        verdict = self._normalize_verdict(raw)
        self.verdicts[case_id] = verdict
        self.last_result = json.dumps({"case_id": case_id, "verdict": verdict, "raw": raw.strip()[:500]})
        self.total_verifications += 1

        # Persist minimal case metadata
        self.metadata[f"{case_id}:scope"] = scope
        self.proofs[case_id] = [Proof(url=u, note="") for u in proof_urls]

    @gl.public.write
    def pause(self) -> None:
        assert gl.message.sender_address == self.owner, "owner only"
        self.paused = True

    @gl.public.write
    def unpause(self) -> None:
        assert gl.message.sender_address == self.owner, "owner only"
        self.paused = False

    @gl.public.write
    def transfer_ownership(self, new_owner: str) -> None:
        assert gl.message.sender_address == self.owner, "owner only"
        assert len(new_owner) > 0, "new_owner required"
        self.owner = new_owner
