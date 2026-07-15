import asyncio
import json
from pathlib import Path
from typing import Any

from app.agent.graph import ask_agent


CASES_FILE = Path(__file__).with_name(
    "cases.json"
)


def contains_required_terms(
    answer: str,
    required_terms: list[str],
) -> bool:
    normalized_answer = answer.lower()

    return all(
        term.lower() in normalized_answer
        for term in required_terms
    )


async def evaluate_case(
    case: dict[str, Any],
) -> dict[str, Any]:
    result = await ask_agent(
        message=case["query"],
        history=[],
        roles={case["role"]},
    )

    answer = result["answer"]
    tools_used = result["tools_used"]

    tool_passed = (
        case["expected_tool"]
        in tools_used
    )

    content_passed = contains_required_terms(
        answer=answer,
        required_terms=case.get(
            "required_terms",
            [],
        ),
    )

    passed = (
        tool_passed
        and content_passed
    )

    return {
        "name": case["name"],
        "query": case["query"],
        "passed": passed,
        "tool_passed": tool_passed,
        "content_passed": content_passed,
        "expected_tool": case[
            "expected_tool"
        ],
        "tools_used": tools_used,
        "answer": answer,
    }


async def main() -> None:
    cases = json.loads(
        CASES_FILE.read_text(
            encoding="utf-8"
        )
    )

    results: list[dict[str, Any]] = []

    for case in cases:
        try:
            result = await evaluate_case(
                case
            )
        except Exception as exc:
            result = {
                "name": case["name"],
                "query": case["query"],
                "passed": False,
                "error": (
                    f"{type(exc).__name__}: "
                    f"{exc}"
                ),
            }

        results.append(result)

        status = (
            "PASS"
            if result["passed"]
            else "FAIL"
        )

        print(
            f"[{status}] "
            f"{result['name']}"
        )

        if "tools_used" in result:
            print(
                "  Expected tool:",
                result["expected_tool"],
            )
            print(
                "  Tools used:",
                result["tools_used"],
            )

        if "error" in result:
            print(
                "  Error:",
                result["error"],
            )

    passed_count = sum(
        result["passed"]
        for result in results
    )

    total_count = len(results)

    pass_rate = (
        passed_count / total_count
        if total_count
        else 0
    )

    print()
    print(
        f"Passed: {passed_count}/"
        f"{total_count}"
    )
    print(
        f"Pass rate: "
        f"{pass_rate:.0%}"
    )

    output_path = Path(
        "evaluation/results.json"
    )

    output_path.write_text(
        json.dumps(
            {
                "passed": passed_count,
                "total": total_count,
                "pass_rate": pass_rate,
                "results": results,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    print(
        f"Results written to "
        f"{output_path}"
    )


if __name__ == "__main__":
    asyncio.run(main())