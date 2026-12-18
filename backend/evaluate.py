from app.services.intent import detect_intent


TEST_CASES = [
    (
        "What is the status of my latest claim?",
        "latest_claim",
    ),

    (
        "How much premium have I paid?",
        "premium_paid",
    ),

    (
        "What does my policy cover?",
        "policy_coverage",
    ),

    (
        "Who are my beneficiaries?",
        "beneficiaries",
    ),

    (
        "Show my policy details",
        "policy_details",
    ),

    (
        "Show my claim history",
        "all_claims",
    ),

    (
        "Show my policy transactions",
        "transactions",
    ),
]


def main():

    correct = 0

    for question, expected in TEST_CASES:

        actual = detect_intent(
            question
        )

        status = (
            "PASS"
            if actual == expected
            else "FAIL"
        )

        if actual == expected:
            correct += 1

        print(
            f"[{status}] "
            f"{question} "
            f"→ {actual}"
        )

    accuracy = (
        correct / len(TEST_CASES)
    ) * 100

    print()
    print(
        f"Intent Accuracy: {accuracy:.2f}%"
    )


if __name__ == "__main__":
    main()