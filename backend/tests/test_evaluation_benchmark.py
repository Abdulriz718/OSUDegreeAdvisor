import pytest
from app.evaluation.evaluator import evaluator


def test_benchmark_accuracy_threshold():
    """Verify that RAG advisor achieves at least 85% accuracy on benchmark test suite."""
    summary = evaluator.run_benchmark()

    accuracy = summary["accuracy_percentage"]
    total = summary["total_questions"]
    passed = summary["total_passed"]

    print(f"\nEvaluation Benchmark Result: {accuracy}% ({passed}/{total})")

    # Assert accuracy satisfies the target resume benchmark (>= 85%)
    assert accuracy >= 85.0, f"Expected benchmark accuracy >= 85%, got {accuracy}%"

    # Verify category baselines
    for cat, stats in summary["category_breakdown"].items():
        assert stats["total"] > 0, f"Category {cat} had no test cases"
