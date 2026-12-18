"""Reference model for relay.yml. No Git, network or repository writes."""
import re


def route(review, head):
    """Return a verification task, or None for irrelevant events."""
    if not isinstance(head, str) or not re.fullmatch(r"[0-9a-f]{40}", head):
        return None
    if review.get("status") != "completed" or review.get("commit_sha") != head:
        return None
    unresolved = review.get("has_unresolved_findings")
    if unresolved is True:
        return "CHECK_FINDINGS"
    if unresolved is False and review.get("has_any_findings") is False:
        return "VERIFY_CHECKS"
    return "HOLD"
