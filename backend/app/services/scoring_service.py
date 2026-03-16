from app.schemas import ClaimClassificationResult, EvidenceItem, FakeNewsResult


class ScoringService:
    def score(
        self,
        fake_news: FakeNewsResult,
        claim_type: ClaimClassificationResult,
        evidence: list[EvidenceItem],
    ) -> tuple[int, str]:
        score = 50

        # ── Verdict impact ──
        if fake_news.verdict == "REAL":
            score += int(fake_news.confidence * 30)
        elif fake_news.verdict == "FAKE":
            score -= int(fake_news.confidence * 40)
        else:
            # UNCERTAIN — mild penalty
            score -= 10

        # ── Claim type impact ──
        risky_claims = {
            "financial_scam": -18,
            "job_offer": -10,
            "health_claim": -8,
            "govt_scheme": -3,
            "news": 5,
        }
        score += risky_claims.get(claim_type.label, 0)

        # ── Evidence stance impact ──
        for item in evidence:
            if item.stance == "supports":
                score += 8
            elif item.stance == "contradicts":
                score -= 12

        # ── Hybrid source bonus/penalty ──
        # If heuristic had to override model, apply extra penalty
        if "heuristic" in fake_news.model_source and fake_news.verdict == "FAKE":
            score -= 5

        score = max(0, min(100, score))
        explanation = self._build_explanation(score, fake_news, claim_type, evidence)
        return score, explanation

    def _build_explanation(
        self,
        score: int,
        fake_news: FakeNewsResult,
        claim_type: ClaimClassificationResult,
        evidence: list[EvidenceItem],
    ) -> str:
        parts = []

        if fake_news.verdict == "FAKE":
            parts.append(f"Flagged as FAKE with {fake_news.confidence:.0%} confidence")
        elif fake_news.verdict == "REAL":
            parts.append(f"Classified as REAL with {fake_news.confidence:.0%} confidence")
        else:
            parts.append("Classification is UNCERTAIN — insufficient confidence")

        label_readable = claim_type.label.replace("_", " ")
        parts.append(f"Detected claim type: {label_readable}")

        contradicting = sum(1 for e in evidence if e.stance == "contradicts")
        supporting = sum(1 for e in evidence if e.stance == "supports")
        if contradicting > 0:
            parts.append(f"{contradicting} contradicting evidence signal(s) found")
        if supporting > 0:
            parts.append(f"{supporting} supporting evidence signal(s) found")

        if "heuristic" in fake_news.model_source:
            parts.append("Heuristic pattern analysis was used alongside model")

        return ". ".join(parts) + f". Final credibility score: {score}/100."
