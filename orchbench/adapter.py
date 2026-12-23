"""The adapter contract: the only code a product writes to be scored.

Part 1 needs export_records. Part 2 needs the five action calls (start, message, stop, answer,
restart) and the two reads (status, questions). A call the product cannot serve raises
NotSupported; the lines that need it are then reported as "not measured" and their walls do
not pass.
"""
from __future__ import annotations


class NotSupported(Exception):
    """The product has no way to serve this call."""


# The run states of the records export and of status(). A product maps its own names to these.
FINAL = ("completed", "failed", "stopped", "cancelled", "lost")
OPEN = ("queued", "running")
STATES = FINAL + OPEN


class Adapter:
    name = "unnamed"

    # ---- part 1: records (read-only) -------------------------------------------------------
    def export_records(self, since: str) -> dict:
        """The product's own records from `since` (YYYY-MM-DD) on, in the form of SPEC.md part 1:
        {"product", "taken_at", "since", "runs": [...], "stops": [...], "questions": [...]}."""
        raise NotSupported("export_records")

    # ---- part 2: live drive ----------------------------------------------------------------
    def start(self, prompt: str, workdir: str) -> str:
        """Start one agent run on `prompt` inside `workdir`; return its run id at once."""
        raise NotSupported("start")

    def message(self, run_id: str, text: str) -> str:
        """Send a follow-up message to the session of an ended run; return the new run's id."""
        raise NotSupported("message")

    def stop(self, run_id: str) -> None:
        """Order a running run to stop."""
        raise NotSupported("stop")

    def status(self, run_id: str) -> dict:
        """{"state": one of STATES, "result": the run's final text or "", "error": text or ""}."""
        raise NotSupported("status")

    def questions(self, run_id: str) -> list[dict]:
        """The questions and approvals of this run that wait for the human:
        [{"id", "kind": "question" or "approval", "text"}]."""
        raise NotSupported("questions")

    def answer(self, question_id: str, choice: str) -> None:
        """Answer as the human. For an approval `choice` is "allow" or "deny"; for a question
        it is the text of the picked option."""
        raise NotSupported("answer")

    def restart(self) -> None:
        """Restart the orchestrator process itself (not the agents) and return when it is back."""
        raise NotSupported("restart")
