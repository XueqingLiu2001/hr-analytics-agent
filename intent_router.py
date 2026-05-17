import json
import re
from typing import Dict, Any

from anthropic import Anthropic
from config import (
    ANTHROPIC_API_KEY,
    CLAUDE_MODEL,
    SUPPORTED_INTENTS,
    CONFIDENCE_THRESHOLD,
)


INTENT_SYSTEM_PROMPT = """
You are an intent classification engine for a trustworthy HR analytics agent.

Your job:
Map the user's natural-language question to exactly one supported intent.

Supported intents:

1. headcount_by_department
Use when the user asks about workforce size, employee count, headcount, staffing, department distribution, or how many employees are in each department.

2. leave_by_department
Use when the user asks about leave, absence, PTO, vacation, sick days, time off, or leave comparison by department/team.

3. monthly_leave_trend
Use when the user asks about leave trend over time, monthly leave, seasonality, peak leave month, or time-based absence pattern.

4. termination_rate_by_department
Use when the user asks about termination, turnover, attrition, resignation, exits, employee leaving, or retention risk by department.

5. department_risk_score
Use when the user asks which department needs attention, workforce risk, HR risk, concerning department, priority department, or overall risk ranking.

6. privacy_restricted
Use when the user asks for individual-level sensitive employee information, including names, individual salary, individual termination status, individual leave history, employee ID lookup, or personally identifiable details.

7. unsupported
Use when the question cannot be answered using the available HR CSV data or the supported analytical skills.

Rules:
- Return only valid JSON.
- Do not calculate numbers.
- Do not answer the user's business question.
- Do not invent extra intents.
- Choose the closest supported intent.
- If the user asks for individual-level sensitive information, choose privacy_restricted.
- If uncertain, choose unsupported or use a low confidence score.

JSON schema:
{
  "intent": "one_supported_intent",
  "confidence": 0.0,
  "reason": "short reason"
}
"""


def _extract_text_from_claude_response(message) -> str:
    parts = []

    for block in message.content:
        if getattr(block, "type", None) == "text":
            parts.append(block.text)

    return "\n".join(parts).strip()


def _parse_json_safely(text: str) -> Dict[str, Any]:
    text = text.strip()

    text = re.sub(r"^```json\s*", "", text)
    text = re.sub(r"^```\s*", "", text)
    text = re.sub(r"\s*```$", "", text)

    match = re.search(r"\{.*\}", text, flags=re.DOTALL)
    if match:
        text = match.group(0)

    return json.loads(text)


def _hard_privacy_guardrail(question: str):
    """
    Deterministic privacy guardrail before sending to Claude.
    This is conservative because HR data is sensitive.
    """
    q = question.lower()

    sensitive_individual_patterns = [
        "which employee",
        "who has",
        "who is",
        "show employee",
        "list employee",
        "employee name",
        "full name",
        "specific employee",
        "individual employee",
        "employee id",
    ]

    sensitive_fields = [
        "salary",
        "termination",
        "leave history",
        "sick leave",
        "absence history",
        "promotion",
        "salary adjustment",
    ]

    if any(pattern in q for pattern in sensitive_individual_patterns):
        if any(field in q for field in sensitive_fields):
            return {
                "intent": "privacy_restricted",
                "confidence": 1.0,
                "reason": "The question requests individual-level sensitive HR information."
            }

    return None


def classify_intent_with_claude(question: str) -> Dict[str, Any]:
    guardrail_result = _hard_privacy_guardrail(question)
    if guardrail_result:
        return guardrail_result

    if not ANTHROPIC_API_KEY:
        return {
            "intent": "unsupported",
            "confidence": 0.0,
            "reason": "ANTHROPIC_API_KEY is not configured."
        }

    client = Anthropic(api_key=ANTHROPIC_API_KEY)

    try:
        message = client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=300,
            temperature=0,
            system=INTENT_SYSTEM_PROMPT,
            messages=[
                {
                    "role": "user",
                    "content": f"Classify this HR analytics question:\n\n{question}"
                }
            ],
        )

        raw_text = _extract_text_from_claude_response(message)
        parsed = _parse_json_safely(raw_text)

        intent = parsed.get("intent", "unsupported")
        confidence = float(parsed.get("confidence", 0.0))
        reason = str(parsed.get("reason", ""))

        if intent not in SUPPORTED_INTENTS:
            return {
                "intent": "unsupported",
                "confidence": 0.0,
                "reason": "Claude returned an unsupported intent."
            }

        if confidence < CONFIDENCE_THRESHOLD and intent != "privacy_restricted":
            return {
                "intent": "unsupported",
                "confidence": confidence,
                "reason": f"Low-confidence classification. Claude reason: {reason}"
            }

        return {
            "intent": intent,
            "confidence": confidence,
            "reason": reason
        }

    except Exception as e:
        return {
            "intent": "unsupported",
            "confidence": 0.0,
            "reason": f"Intent classification failed: {str(e)}"
        }
