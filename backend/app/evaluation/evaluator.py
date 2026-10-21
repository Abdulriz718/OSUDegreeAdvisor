import json
import time
from pathlib import Path
from typing import Dict, List, Any

from app.schemas.chat import ChatRequest
from app.services.rag import rag_service


class Evaluator:
    """Benchmark evaluation harness for OSU Degree Advisor RAG system."""

    def __init__(self):
        self.root_dir = Path(__file__).resolve().parent.parent.parent.parent
        self.dataset_path = self.root_dir / "data" / "evaluation" / "eval_dataset.json"
        self.results_path = self.root_dir / "data" / "evaluation" / "eval_results.json"
        self.report_path = self.root_dir / "data" / "evaluation" / "EVALUATION_REPORT.md"

    def load_dataset(self) -> List[Dict[str, Any]]:
        if not self.dataset_path.exists():
            raise FileNotFoundError(f"Evaluation dataset not found at {self.dataset_path}")
        with open(self.dataset_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def evaluate_item(self, item: Dict[str, Any]) -> Dict[str, Any]:
        """Run single evaluation question and grade retrieval and answer accuracy."""
        question = item["question"]
        expected_codes = item.get("expected_course_codes", [])
        expected_keywords = item.get("expected_keywords", [])
        expected_sources = item.get("expected_source_types", [])

        start_time = time.time()
        response = rag_service.generate_response(ChatRequest(message=question))
        latency_ms = round((time.time() - start_time) * 1000, 2)

        answer = response.answer
        citations = response.citations

        # 1. Retrieval Hit: check if expected course codes appear in citations
        citation_texts = [
            f"{c.title} {c.course_code or ''} {c.snippet}".upper()
            for c in citations
        ]
        all_citation_text = " ".join(citation_texts)

        if expected_codes:
            code_hits = [
                code for code in expected_codes
                if code.upper() in all_citation_text or code.upper() in answer.upper()
            ]
            retrieval_pass = len(code_hits) > 0
        else:
            retrieval_pass = len(citations) > 0

        # 2. Source Type Hit
        cited_sources = [c.source_type for c in citations]
        source_pass = any(s in cited_sources for s in expected_sources) if expected_sources else True

        # 3. Keyword Recall
        matched_keywords = []
        for kw in expected_keywords:
            if kw.lower() in answer.lower():
                matched_keywords.append(kw)

        keyword_recall = (
            len(matched_keywords) / len(expected_keywords) if expected_keywords else 1.0
        )
        answer_pass = keyword_recall >= 0.5 or (len(expected_keywords) > 0 and len(matched_keywords) >= 1)

        # 4. Overall Decision
        overall_pass = retrieval_pass and answer_pass

        return {
            "id": item["id"],
            "category": item["category"],
            "question": question,
            "overall_pass": overall_pass,
            "retrieval_pass": retrieval_pass,
            "source_pass": source_pass,
            "keyword_recall": round(keyword_recall, 2),
            "matched_keywords": matched_keywords,
            "latency_ms": latency_ms,
            "num_citations": len(citations),
            "generated_answer": answer[:200] + "..." if len(answer) > 200 else answer
        }

    def run_benchmark(self) -> Dict[str, Any]:
        """Execute full benchmark over all evaluation items and generate report."""
        dataset = self.load_dataset()
        results = []
        category_stats: Dict[str, Dict[str, int]] = {}

        print(f"Running evaluation benchmark on {len(dataset)} questions...")

        for i, item in enumerate(dataset, start=1):
            res = self.evaluate_item(item)
            results.append(res)

            cat = item["category"]
            if cat not in category_stats:
                category_stats[cat] = {"total": 0, "passed": 0}
            category_stats[cat]["total"] += 1
            if res["overall_pass"]:
                category_stats[cat]["passed"] += 1

            status_str = "PASS" if res["overall_pass"] else "FAIL"
            print(f"  [{i:02d}/{len(dataset)}] [{status_str}] {item['id']}: {item['question'][:50]}... ({res['latency_ms']}ms)")

        total_questions = len(results)
        total_passed = sum(1 for r in results if r["overall_pass"])
        accuracy_pct = round((total_passed / total_questions) * 100, 2)
        avg_latency = round(sum(r["latency_ms"] for r in results) / total_questions, 2)

        summary = {
            "total_questions": total_questions,
            "total_passed": total_passed,
            "accuracy_percentage": accuracy_pct,
            "average_latency_ms": avg_latency,
            "category_breakdown": {
                cat: {
                    "total": stats["total"],
                    "passed": stats["passed"],
                    "accuracy": round((stats["passed"] / stats["total"]) * 100, 1)
                }
                for cat, stats in category_stats.items()
            },
            "detailed_results": results
        }

        # Save JSON results
        self.results_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.results_path, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2)

        # Generate Markdown Report
        self._write_markdown_report(summary)

        print(f"\n==========================================")
        print(f"Benchmark Complete! Accuracy: {accuracy_pct}% ({total_passed}/{total_questions})")
        print(f"Average Latency: {avg_latency}ms")
        print(f"Report written to: {self.report_path}")
        print(f"==========================================")

        return summary

    def _write_markdown_report(self, summary: Dict[str, Any]):
        """Write formatted Markdown report for documentation and resume bullet points."""
        lines = [
            "# OSU Degree Advisor - Evaluation & Benchmark Report",
            "",
            f"**Overall Accuracy**: `{summary['accuracy_percentage']}%` ({summary['total_passed']}/{summary['total_questions']} passed)",
            f"**Average Latency**: `{summary['average_latency_ms']}ms`",
            "",
            "## Category Breakdown",
            "",
            "| Category | Passed / Total | Accuracy |",
            "| :--- | :--- | :--- |",
        ]

        for cat, stats in summary["category_breakdown"].items():
            lines.append(f"| {cat.replace('_', ' ').title()} | {stats['passed']} / {stats['total']} | {stats['accuracy']}% |")

        lines.extend([
            "",
            "## Detailed Benchmark Results",
            "",
            "| ID | Question | Status | Citations | Latency |",
            "| :--- | :--- | :--- | :--- | :--- |",
        ])

        for r in summary["detailed_results"]:
            status_icon = "PASS" if r["overall_pass"] else "FAIL"
            lines.append(f"| {r['id']} | {r['question']} | {status_icon} | {r['num_citations']} | {r['latency_ms']}ms |")

        with open(self.report_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")


evaluator = Evaluator()
