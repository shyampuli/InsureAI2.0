from dataclasses import dataclass

from app.services.intent import detect_intent


@dataclass
class Case:
    question: str
    expected: str
    language: str = "en"


CASES = [
    Case("What is the status of my latest claim?", "latest_claim"),
    Case("How much premium have I paid?", "premium_paid"),
    Case("When is my next premium due?", "premium_due"),
    Case("Show me all my claims.", "claim_history"),
    Case("What does my policy cover?", "coverage"),
    Case("Who are my beneficiaries?", "beneficiaries"),
    Case("Show my recent policy transactions.", "transactions"),
    Case("When does my policy expire?", "renewal"),
    Case("मेरी पॉलिसी कौन सी हैं?", "policy_summary", "hi"),
    Case("నా తాజా క్లెయిమ్ స్థితి ఏమిటి?", "latest_claim", "te"),
    Case("எனது பாலிசி என்ன கவர் செய்கிறது?", "coverage", "ta"),
    Case("Quel est le statut de ma réclamation ?", "latest_claim", "fr"),
]


def run_intent_evaluation():
    details = []
    passed = 0
    for case in CASES:
        actual = detect_intent(case.question, case.language)
        ok = actual == case.expected
        passed += int(ok)
        details.append({
            "question": case.question,
            "expected": case.expected,
            "actual": actual,
            "passed": ok,
        })
    return {"accuracy": passed / len(CASES), "cases": details}
