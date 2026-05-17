from typing import Dict, Any

from anthropic import Anthropic
from config import ANTHROPIC_API_KEY, CLAUDE_MODEL


EXPLANATION_SYSTEM_PROMPT = """
You are an executive HR analytics assistant.

You will receive:
- the user's HR analytics question
- the selected intent
- the selected skill
- the verified calculation result table
- the formula
- the calculation trace
- a recommendation hint

Rules:
- Do not invent numbers.
- Only use numbers shown in the verified result table.
- Keep the answer concise and executive-friendly.
- Use this phrasing style when introducing results:
  "Based on verified calculations, here is ..."
- Do not mention internal tool/skill names such as "Workforce Overview Skill".
- Provide 2-3 practical HR actions.
- Do not expose individual-level employee information.
- Do not mention private chain-of-thought.
- You may mention calculation trace because it is an auditable process log.
"""


def _extract_text_from_claude_response(message) -> str:
    parts = []

    for block in message.content:
        if getattr(block, "type", None) == "text":
            parts.append(block.text)

    return "\n".join(parts).strip()


def _table_preview(table, max_rows: int = 8) -> str:
    if table is None or table.empty:
        return "No result table available."

    return table.head(max_rows).to_markdown(index=False)


def generate_fallback_explanation(question: str, skill_output: Dict[str, Any]) -> str:
    table = skill_output["table"]
    title = skill_output["title"]

    if table is None or table.empty:
        return (
            "Verified Answer:\n"
            "I could not find enough data to answer this question using the current CSV files.\n\n"
            "Recommended Action:\n"
            "Please check whether the required fields exist in the uploaded data."
        )

    top_row = table.iloc[0].to_dict()
    top_summary = ", ".join([f"{k}: {v}" for k, v in top_row.items()])

    return (
        "Verified Answer:\n"
        f"Based on verified calculations, here is the top result: {top_summary}.\n\n"
        "Formula Used:\n"
        f"{skill_output['formula']}\n\n"
        "Recommended HR Action:\n"
        f"{skill_output['recommendation_hint']}"
    )


def generate_executive_explanation(question: str, skill_output: Dict[str, Any]) -> str:
    """
    Claude only explains the verified output.
    It does not calculate metrics directly.
    """
    if not ANTHROPIC_API_KEY:
        return generate_fallback_explanation(question, skill_output)

    table_preview = _table_preview(skill_output["table"])

    user_prompt = f"""
User question:
{question}

Selected intent:
{skill_output["intent"]}

Selected skill:
{skill_output["skill_name"]}

Verified result table preview:
{table_preview}

Formula:
{skill_output["formula"]}

Calculation trace:
{chr(10).join([f"- {step}" for step in skill_output["trace"]])}

Recommendation hint:
{skill_output["recommendation_hint"]}

Write the final answer for an HR leader.
"""

    try:
        client = Anthropic(api_key=ANTHROPIC_API_KEY)

        message = client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=700,
            temperature=0.2,
            system=EXPLANATION_SYSTEM_PROMPT,
            messages=[
                {
                    "role": "user",
                    "content": user_prompt
                }
            ],
        )

        return _extract_text_from_claude_response(message)

    except Exception as e:
        fallback = generate_fallback_explanation(question, skill_output)
        return (
            f"{fallback}\n\n"
            f"Note: Claude explanation generation failed, so a template-based explanation was used. "
            f"Error: {str(e)}"
        )
