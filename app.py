import html
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

from data_loader import load_data, filter_employee_snapshot, filter_leave_year
from intent_router import classify_intent_with_claude
from skills import get_skill_registry
from response_generator import generate_executive_explanation


st.set_page_config(
    page_title="HR Analytics Chatbot",
    layout="wide",
)


@st.cache_data
def cached_load_data():
    return load_data()


def inject_minimal_chat_styles():
    st.markdown(
        """
        <style>
        .main > div.block-container {
            padding-top: 1.5rem;
            max-width: 980px;
        }
        .landing-title {
            text-align: center;
            font-size: 2.4rem;
            font-weight: 600;
            line-height: 1.2;
            letter-spacing: -0.02em;
            margin: 0 0 1rem 0;
        }
        .landing-shell {
            max-width: 860px;
            margin: 0 auto;
        }
        .example-row button {
            width: 100%;
            border-radius: 999px;
            height: 38px;
            padding: 0.25rem 0.75rem;
            font-size: 0.96rem;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }
        .stForm {
            border: 1px solid #d7dbe2;
            border-radius: 999px;
            padding: 0.25rem 0.4rem 0.25rem 0.85rem;
            background: #ffffff;
        }
        .stForm input {
            border: none !important;
            box-shadow: none !important;
            background: transparent !important;
        }
        .stForm button[kind="secondaryFormSubmit"] {
            border-radius: 999px;
            height: 34px;
            min-width: 68px;
            font-weight: 500;
            border: 1px solid #cfd6df;
            background: #f8fafc;
        }
        .chat-row {
            margin: 0.35rem 0 0.75rem 0;
        }
        .chat-label {
            font-size: 0.78rem;
            color: #6b7280;
            margin-bottom: 0.28rem;
            letter-spacing: 0.02em;
            text-transform: uppercase;
        }
        .chat-bubble-user {
            background: #f3f4f6;
            border: 1px solid #e5e7eb;
            border-radius: 12px;
            padding: 0.7rem 0.9rem;
            white-space: pre-wrap;
            text-align: left;
        }
        .chat-user-wrap {
            display: flex;
            justify-content: flex-end;
        }
        .chat-user-inner {
            max-width: 78%;
            min-width: 120px;
        }
        .chat-bubble-assistant {
            background: #ffffff;
            border: 1px solid #e5e7eb;
            border-radius: 12px;
            padding: 0.7rem 0.9rem;
            white-space: pre-wrap;
            text-align: left;
        }
        .thinking-wrap {
            display: inline-flex;
            align-items: center;
            gap: 0.55rem;
            color: #374151;
        }
        .thinking-spinner {
            width: 14px;
            height: 14px;
            border: 2px solid #d1d5db;
            border-top-color: #4b5563;
            border-radius: 50%;
            animation: spin 0.8s linear infinite;
            display: inline-block;
        }
        @keyframes spin {
            to { transform: rotate(360deg); }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def init_state():
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "pending_question" not in st.session_state:
        st.session_state.pending_question = None
    if "pending_stage" not in st.session_state:
        st.session_state.pending_stage = None


def resolve_data_context(employee_info_raw, employee_leave_raw):
    selected_snapshot_year = int(
        sorted(employee_info_raw["Snapshot Year"].dropna().astype(int).unique(), reverse=True)[0]
    )
    selected_leave_year = int(
        sorted(employee_leave_raw["Leave Year"].dropna().astype(int).unique(), reverse=True)[0]
    )

    employee_info_snapshot = filter_employee_snapshot(employee_info_raw, selected_snapshot_year)
    employee_leave_year = filter_leave_year(employee_leave_raw, selected_leave_year)

    return employee_info_snapshot, employee_leave_year, selected_snapshot_year, selected_leave_year


def build_calculation_trace_code(intent: str, snapshot_year: int, leave_year: int) -> str:
    snippets = {
        "headcount_by_department": f"""# Headcount by Department
employee_info_snapshot = employee_info[employee_info["Snapshot Year"] == {snapshot_year}]
headcount = (
    employee_info_snapshot.groupby("Department", dropna=False)["Employee ID"]
    .nunique()
    .reset_index(name="Headcount")
    .sort_values("Headcount", ascending=False)
)
headcount["Share"] = headcount["Headcount"] / headcount["Headcount"].sum()
""",
        "leave_by_department": f"""# Average Leave Days by Department
employee_info_snapshot = employee_info[employee_info["Snapshot Year"] == {snapshot_year}]
employee_leave_year = employee_leave[employee_leave["Leave Year"] == {leave_year}]
approved = employee_leave_year[
    employee_leave_year["Approval Status"].astype(str).str.lower().str.strip() == "approved"
]
merged = approved.merge(employee_info_snapshot, left_on="Staff ID", right_on="Employee ID", how="left")
leave_summary = merged.groupby("Department", dropna=False)["Length of Leave (Days)"].sum().reset_index(name="Total Leave Days")
headcount = employee_info_snapshot.groupby("Department", dropna=False)["Employee ID"].nunique().reset_index(name="Headcount")
result = leave_summary.merge(headcount, on="Department", how="left")
result["Avg Leave Days per Employee"] = result["Total Leave Days"] / result["Headcount"].replace(0, pd.NA)
""",
        "monthly_leave_trend": f"""# Monthly Leave Trend
employee_leave_year = employee_leave[employee_leave["Leave Year"] == {leave_year}]
approved = employee_leave_year[
    employee_leave_year["Approval Status"].astype(str).str.lower().str.strip() == "approved"
].copy()
approved["Month"] = approved["Start Date"].dt.to_period("M").astype(str)
trend = (
    approved.groupby("Month", dropna=False)
    .agg(
        Total_Leave_Days=("Length of Leave (Days)", "sum"),
        Leave_Applications=("Application ID", "nunique")
    )
    .reset_index()
    .sort_values("Month")
)
""",
        "termination_rate_by_department": f"""# Termination Rate by Department
employee_info_snapshot = employee_info[employee_info["Snapshot Year"] == {snapshot_year}]
result = (
    employee_info_snapshot.groupby("Department", dropna=False)
    .agg(
        Headcount=("Employee ID", "nunique"),
        Terminated_Employees=("Termination?", lambda s: (s.astype(str).str.lower().str.strip() == "yes").sum())
    )
    .reset_index()
)
result["Termination Rate"] = result["Terminated_Employees"] / result["Headcount"].replace(0, pd.NA)
""",
        "department_risk_score": f"""# Department Risk Score
employee_info_snapshot = employee_info[employee_info["Snapshot Year"] == {snapshot_year}]
employee_leave_year = employee_leave[employee_leave["Leave Year"] == {leave_year}]
approved = employee_leave_year[
    employee_leave_year["Approval Status"].astype(str).str.lower().str.strip() == "approved"
]
merged = approved.merge(employee_info_snapshot, left_on="Staff ID", right_on="Employee ID", how="left")
leave_metric = merged.groupby("Department", dropna=False)["Length of Leave (Days)"].sum().reset_index(name="Total Leave Days")

people = employee_info_snapshot.groupby("Department", dropna=False).agg(
    Headcount=("Employee ID", "nunique"),
    Terminated=("Termination?", lambda s: (s.astype(str).str.lower().str.strip() == "yes").sum()),
    Promotion_Rate=("Promotion?", lambda s: (s.astype(str).str.lower().str.strip() == "yes").mean()),
    Salary_Adjustment_Rate=("Salary Adjustment?", lambda s: (s.astype(str).str.lower().str.strip() == "yes").mean()),
).reset_index()

people["Termination Rate"] = people["Terminated"] / people["Headcount"].replace(0, pd.NA)
risk = people.merge(leave_metric, on="Department", how="left")
# Normalize and combine: 40% termination + 30% leave + 20% low promotion + 10% low salary adjustment
""",
    }

    return snippets.get(
        intent,
        "# No calculation code available for this intent.\n# Please ask a supported HR analytics question.",
    )


def process_question(
    question: str,
    employee_info_snapshot,
    employee_leave_year,
    selected_snapshot_year: int,
    selected_leave_year: int,
):
    skill_registry = get_skill_registry()

    intent_result = classify_intent_with_claude(question)
    intent = intent_result["intent"]

    print(
        "[Intent Recognition] "
        f"intent={intent_result.get('intent')} "
        f"confidence={intent_result.get('confidence')} "
        f"reason={intent_result.get('reason')}"
    )

    if intent == "privacy_restricted":
        return {
            "answer": (
                "This question appears to request individual-level sensitive employee information. "
                "This prototype only supports aggregated HR analytics, such as department-level headcount, "
                "leave, termination, and risk metrics."
            ),
            "trace_code": "# Privacy guardrail triggered.\nraise PermissionError('Individual-level sensitive HR information is restricted.')",
        }

    if intent == "unsupported" or intent not in skill_registry:
        return {
            "answer": (
                "I cannot verify this question with the current HR analytics skills. "
                "Please ask about headcount, leave by department, monthly leave trend, "
                "termination rate, or department risk score."
            ),
            "trace_code": "# No skill selected.\n# Reason: intent unsupported or confidence below threshold.",
        }

    skill_function = skill_registry[intent]

    skill_output = skill_function(
        employee_info=employee_info_snapshot,
        employee_leave=employee_leave_year,
        snapshot_year=selected_snapshot_year,
        leave_year=selected_leave_year,
    )

    answer = generate_executive_explanation(question, skill_output)

    return {
        "answer": answer,
        "trace_code": build_calculation_trace_code(intent, selected_snapshot_year, selected_leave_year),
    }


def render_message(role: str, content: str):
    if role == "assistant":
        left, right = st.columns([8.5, 3.5], gap="small")
        with left:
            st.markdown('<div class="chat-row"><div class="chat-label">HR Assistant</div></div>', unsafe_allow_html=True)
            with st.container(border=True):
                st.markdown(content)
        with right:
            st.empty()
        return

    left, right = st.columns([3.5, 8.5], gap="small")
    with left:
        st.empty()
    with right:
        st.markdown(
            '<div class="chat-row"><div class="chat-label" style="text-align:right;">User</div></div>',
            unsafe_allow_html=True,
        )
        safe_text = html.escape(content).replace("\n", "<br>")
        st.markdown(
            (
                '<div class="chat-user-wrap">'
                '<div class="chat-user-inner">'
                f'<div class="chat-bubble-user">{safe_text}</div>'
                '</div></div>'
            ),
            unsafe_allow_html=True,
        )


def append_and_render_assistant(result):
    st.session_state.messages.append(
        {
            "role": "assistant",
            "content": result["answer"],
            "trace_code": result.get("trace_code", ""),
        }
    )

    render_message("assistant", result["answer"])
    trace_code = result.get("trace_code", "")
    if trace_code:
        with st.expander("Calculation Trace", expanded=False):
            st.code(trace_code, language="python")


def render_assistant_thinking():
    left, right = st.columns([8.5, 3.5], gap="small")
    with left:
        st.markdown('<div class="chat-row"><div class="chat-label">HR Assistant</div></div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="thinking-wrap" style="margin: 0.05rem 0 0.75rem 0;">'
            '<span class="thinking-spinner"></span><span>Thinking...</span></div>',
            unsafe_allow_html=True,
        )
    with right:
        st.empty()


def render_history():
    for msg in st.session_state.messages:
        render_message(msg["role"], msg["content"])
        if msg["role"] == "assistant" and msg.get("trace_code"):
            with st.expander("Calculation Trace", expanded=False):
                st.code(msg["trace_code"], language="python")


def render_landing_input():
    st.markdown("<div style='height:22vh;'></div>", unsafe_allow_html=True)
    st.markdown('<div class="landing-title">How can I help?</div>', unsafe_allow_html=True)

    shell_left, shell_mid, shell_right = st.columns([1.2, 8.6, 1.2], gap="small")
    with shell_mid:
        st.markdown('<div class="landing-shell">', unsafe_allow_html=True)
        with st.form("center_prompt_form", clear_on_submit=True):
            input_col, send_col = st.columns([8.8, 1.2], gap="small")
            with input_col:
                prompt = st.text_input(
                    "",
                    placeholder="Ask anything about HR analytics...",
                    label_visibility="collapsed",
                )
            with send_col:
                submitted = st.form_submit_button("Send", use_container_width=True)
        st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="example-row">', unsafe_allow_html=True)
    ex_left, ex_mid, ex_right = st.columns([2.6, 4.8, 2.6], gap="small")
    with ex_mid:
        cols = st.columns(3, gap="small")
    q1 = "Show headcount by department"
    q2 = "Which department has the highest average leave days?"
    q3 = "Which department shoud HR pay attention first?"

    picked = None
    with ex_mid:
        with cols[0]:
            if st.button(q1):
                picked = q1
        with cols[1]:
            if st.button(q2):
                picked = q2
        with cols[2]:
            if st.button(q3):
                picked = q3
    st.markdown("</div>", unsafe_allow_html=True)

    if picked:
        return picked
    if submitted and prompt.strip():
        return prompt.strip()
    return None


def run_chat_turn(question, employee_info_snapshot, employee_leave_year, snapshot_year, leave_year):
    st.session_state.messages.append({"role": "user", "content": question})
    render_message("user", question)

    render_assistant_thinking()
    result = process_question(
        question=question,
        employee_info_snapshot=employee_info_snapshot,
        employee_leave_year=employee_leave_year,
        selected_snapshot_year=snapshot_year,
        selected_leave_year=leave_year,
    )

    append_and_render_assistant(result)


def main():
    inject_minimal_chat_styles()
    init_state()

    try:
        employee_info_raw, employee_leave_raw = cached_load_data()
    except Exception as e:
        st.error(
            "Failed to load CSV files. Please make sure the files exist in the data folder "
            "and are named Employee_Information.csv and Employee_Leave.csv."
        )
        st.exception(e)
        return

    employee_info_snapshot, employee_leave_year, snapshot_year, leave_year = resolve_data_context(
        employee_info_raw, employee_leave_raw
    )

    if not st.session_state.messages and not st.session_state.pending_question:
        first_question = render_landing_input()
        if first_question:
            st.session_state.pending_question = first_question
            st.session_state.pending_stage = "hydrate_chat"
            st.rerun()
        return

    if st.session_state.pending_stage == "hydrate_chat" and st.session_state.pending_question:
        st.session_state.messages.append({"role": "user", "content": st.session_state.pending_question})
        st.session_state.pending_stage = "process_pending"
        st.rerun()
        return

    render_history()

    if st.session_state.pending_stage == "process_pending" and st.session_state.pending_question:
        pending = st.session_state.pending_question
        st.session_state.pending_question = None
        st.session_state.pending_stage = None

        render_assistant_thinking()
        result = process_question(
            question=pending,
            employee_info_snapshot=employee_info_snapshot,
            employee_leave_year=employee_leave_year,
            selected_snapshot_year=snapshot_year,
            selected_leave_year=leave_year,
        )

        append_and_render_assistant(result)
        st.rerun()
        return

    follow_up = st.chat_input("Ask a follow-up...")
    if follow_up:
        run_chat_turn(
            follow_up,
            employee_info_snapshot,
            employee_leave_year,
            snapshot_year,
            leave_year,
        )


if __name__ == "__main__":
    main()






