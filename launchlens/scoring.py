"""Versioned, explainable readiness policy; no applicable coverage means no score."""

from decimal import Decimal, ROUND_HALF_UP

POLICY_VERSION = "1.0"
WEIGHTS = {"security": Decimal(".40"), "reliability": Decimal(".30"),
           "configuration": Decimal(".20"), "efficiency": Decimal(".10")}
PENALTIES = {"critical": 30, "high": 20, "medium": 10, "low": 3, "info": 0}


def score_analysis(analysis):
    findings = list({finding["id"]: finding for finding in analysis["findings"]}.values())
    applicable = {check["category"] for check in analysis["checks"]}
    categories = {}
    deductions = []
    for category in WEIGHTS:
        total = Decimal(0)
        for finding in findings:
            if finding["category"] != category:
                continue
            penalty = Decimal(PENALTIES[finding["severity"]])
            if finding["certainty"] == "potential risk":
                penalty /= 2
            total += penalty
            deductions.append({"id": finding["id"], "rule_id": finding["rule_id"],
                               "category": category, "points": float(penalty),
                               "reason": "Half weight for a potential risk." if finding["certainty"] == "potential risk" else "Full weight for confirmed configuration."})
        categories[category] = float(max(Decimal(0), 100 - total)) if category in applicable else None
    weight = sum((WEIGHTS[c] for c in applicable if c in WEIGHTS), Decimal(0))
    complete = analysis["coverage"]["complete"] and analysis["coverage"]["deployment_files"] > 0 and weight > 0
    overall = None
    if complete:
        raw = sum(Decimal(str(categories[c])) * WEIGHTS[c] for c in WEIGHTS if categories[c] is not None) / weight
        overall = int(raw.quantize(Decimal(1), rounding=ROUND_HALF_UP))
    blockers = [finding["id"] for finding in findings if finding["category"] == "security"
                and finding["severity"] in {"critical", "high"} and finding["certainty"] == "confirmed configuration"]
    needs_review = any(f["severity"] in {"critical", "high"} for f in findings)
    if not complete:
        decision = "INCOMPLETE"
        rationale = "Supported deployment coverage is absent or unresolved. Numeric overall scoring is withheld. Review any blockers below."
    elif blockers:
        decision = "NO-GO"
        rationale = "Confirmed high/critical security configuration findings block readiness regardless of the numeric score."
    elif needs_review or overall < 80:
        decision = "REVIEW"
        rationale = "High-impact potential risks or a score below 80 require review before deployment."
    else:
        decision = "GO WITH CHECKS"
        rationale = "No blocking issue was found by the supported rules. Complete runtime testing and manual security review before deployment."
    return {"policy_version": POLICY_VERSION, "overall": overall, "categories": categories,
            "deductions": deductions, "decision": decision, "rationale": rationale,
            "blockers": blockers, "weights": {c: float(w) for c, w in WEIGHTS.items()}}
