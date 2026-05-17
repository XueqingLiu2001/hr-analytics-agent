import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

EMPLOYEE_INFO_PATH = os.getenv(
    "EMPLOYEE_INFO_PATH",
    str(DATA_DIR / "Employee_Information.csv")
)

EMPLOYEE_LEAVE_PATH = os.getenv(
    "EMPLOYEE_LEAVE_PATH",
    str(DATA_DIR / "Employee_Leave.csv")
)

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")

# You can replace this with the exact model available in your Anthropic Console.
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-6")

CONFIDENCE_THRESHOLD = 0.65

SUPPORTED_INTENTS = [
    "headcount_by_department",
    "leave_by_department",
    "monthly_leave_trend",
    "termination_rate_by_department",
    "department_risk_score",
    "privacy_restricted",
    "unsupported",
]
