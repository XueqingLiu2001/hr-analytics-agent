import pandas as pd
import numpy as np
from data_loader import build_merged_leave_data


def _yes_rate(series: pd.Series) -> float:
    if len(series) == 0:
        return 0.0

    clean = series.astype(str).str.lower().str.strip()
    return (clean == "yes").mean()


def _yes_count(series: pd.Series) -> int:
    clean = series.astype(str).str.lower().str.strip()
    return int((clean == "yes").sum())


def _minmax(series: pd.Series) -> pd.Series:
    series = pd.to_numeric(series, errors="coerce").fillna(0)

    min_val = series.min()
    max_val = series.max()

    if max_val == min_val:
        return pd.Series([0.0] * len(series), index=series.index)

    return (series - min_val) / (max_val - min_val)


def _risk_level(score: float) -> str:
    if score >= 0.67:
        return "High"
    if score >= 0.34:
        return "Medium"
    return "Low"


def _round_numeric(df: pd.DataFrame, decimals: int = 2) -> pd.DataFrame:
    df = df.copy()
    numeric_cols = df.select_dtypes(include=["number"]).columns
    df[numeric_cols] = df[numeric_cols].round(decimals)
    return df


def _format_percent(series: pd.Series) -> pd.Series:
    return series.map(lambda x: f"{x:.2%}")


def calculate_headcount_by_department(
    employee_info: pd.DataFrame,
    employee_leave: pd.DataFrame = None,
    snapshot_year: int = None,
    leave_year: int = None
):
    """
    Skill 1:
    Workforce Overview Skill.
    """
    result = (
        employee_info
        .groupby("Department", dropna=False)["Employee ID"]
        .nunique()
        .reset_index(name="Headcount")
        .sort_values("Headcount", ascending=False)
    )

    total_headcount = result["Headcount"].sum()
    result["Headcount Share"] = result["Headcount"] / total_headcount if total_headcount else 0
    result["Headcount Share"] = _format_percent(result["Headcount Share"])

    trace = [
        f"Filtered Employee_Information.csv to Snapshot Year = {snapshot_year}.",
        "Dropped duplicate Employee ID values within the selected snapshot year.",
        "Grouped employees by Department.",
        "Counted unique Employee ID values as Headcount.",
        "Calculated Headcount Share = Department Headcount / Total Headcount.",
        "Sorted departments by Headcount in descending order."
    ]

    return {
        "intent": "headcount_by_department",
        "skill_name": "Workforce Overview Skill",
        "title": "Headcount by Department",
        "table": result,
        "formula": "Headcount = count of unique Employee ID by Department.",
        "trace": trace,
        "recommendation_hint": (
            "Use this result to identify large workforce groups and decide where deeper leave "
            "or retention analysis may have the largest business impact."
        )
    }


def calculate_leave_by_department(
    employee_info: pd.DataFrame,
    employee_leave: pd.DataFrame,
    snapshot_year: int = None,
    leave_year: int = None
):
    """
    Skill 2:
    Leave Analytics Skill.
    """
    merged = build_merged_leave_data(employee_info, employee_leave)

    approved = merged[
        merged["Approval Status"].astype(str).str.lower().str.strip() == "approved"
    ].copy()

    leave_summary = (
        approved
        .groupby("Department", dropna=False)["Length of Leave (Days)"]
        .sum()
        .reset_index(name="Total Leave Days")
    )

    application_count = (
        approved
        .groupby("Department", dropna=False)["Application ID"]
        .nunique()
        .reset_index(name="Leave Applications")
    )

    headcount = (
        employee_info
        .groupby("Department", dropna=False)["Employee ID"]
        .nunique()
        .reset_index(name="Headcount")
    )

    result = (
        leave_summary
        .merge(application_count, on="Department", how="left")
        .merge(headcount, on="Department", how="left")
    )

    result["Headcount"] = result["Headcount"].fillna(0)
    result["Avg Leave Days per Employee"] = (
        result["Total Leave Days"] / result["Headcount"].replace(0, np.nan)
    ).fillna(0)

    result = result.sort_values("Avg Leave Days per Employee", ascending=False)
    result = _round_numeric(result)

    trace = [
        f"Filtered Employee_Information.csv to Snapshot Year = {snapshot_year}.",
        f"Filtered Employee_Leave.csv to Leave Year = {leave_year}.",
        "Filtered leave records to Approval Status = Approved.",
        "Joined leave records with employee information using Staff ID = Employee ID.",
        "Grouped approved leave records by Department.",
        "Calculated Total Leave Days by summing Length of Leave (Days).",
        "Counted unique leave applications by Department.",
        "Calculated department Headcount using unique Employee ID from the selected snapshot.",
        "Calculated Avg Leave Days per Employee = Total Leave Days / Headcount.",
        "Sorted departments by Avg Leave Days per Employee."
    ]

    return {
        "intent": "leave_by_department",
        "skill_name": "Leave Analytics Skill",
        "title": "Leave by Department",
        "table": result,
        "formula": "Avg Leave Days per Employee = Total Leave Days / Department Headcount.",
        "trace": trace,
        "recommendation_hint": (
            "Departments with high average leave days may require workload review, capacity planning, "
            "manager check-ins, or deeper analysis of leave type concentration."
        )
    }


def calculate_monthly_leave_trend(
    employee_info: pd.DataFrame,
    employee_leave: pd.DataFrame,
    snapshot_year: int = None,
    leave_year: int = None
):
    """
    Skill 3:
    Leave Trend Skill.
    """
    leave = employee_leave.copy()

    approved = leave[
        leave["Approval Status"].astype(str).str.lower().str.strip() == "approved"
    ].copy()

    approved["Month"] = approved["Start Date"].dt.to_period("M").astype(str)

    result = (
        approved
        .groupby("Month", dropna=False)
        .agg(
            Total_Leave_Days=("Length of Leave (Days)", "sum"),
            Leave_Applications=("Application ID", "nunique")
        )
        .reset_index()
        .sort_values("Month")
    )

    result = result.rename(columns={
        "Total_Leave_Days": "Total Leave Days",
        "Leave_Applications": "Leave Applications"
    })

    result = _round_numeric(result)

    trace = [
        f"Filtered Employee_Leave.csv to Leave Year = {leave_year}.",
        "Filtered leave records to Approval Status = Approved.",
        "Converted Start Date into Month format.",
        "Grouped approved leave records by Month.",
        "Calculated Total Leave Days by summing Length of Leave (Days) for each month.",
        "Counted unique leave applications for each month.",
        "Sorted results chronologically."
    ]

    return {
        "intent": "monthly_leave_trend",
        "skill_name": "Leave Trend Skill",
        "title": "Monthly Leave Trend",
        "table": result,
        "formula": "Monthly Leave Days = sum of approved Length of Leave (Days) by Start Date month.",
        "trace": trace,
        "recommendation_hint": (
            "Months with high leave volume may indicate seasonal absence patterns, workforce capacity pressure, "
            "or periods that require more proactive HR planning."
        )
    }


def calculate_termination_rate_by_department(
    employee_info: pd.DataFrame,
    employee_leave: pd.DataFrame = None,
    snapshot_year: int = None,
    leave_year: int = None
):
    """
    Skill 4:
    Retention Risk Skill.
    """
    result = (
        employee_info
        .groupby("Department", dropna=False)
        .agg(
            Headcount=("Employee ID", "nunique"),
            Terminated_Employees=("Termination?", _yes_count)
        )
        .reset_index()
    )

    result = result.rename(columns={
        "Terminated_Employees": "Terminated Employees"
    })

    result["Termination Rate"] = (
        result["Terminated Employees"] / result["Headcount"].replace(0, np.nan)
    ).fillna(0)

    result = result.sort_values("Termination Rate", ascending=False)

    display_result = result.copy()
    display_result["Termination Rate"] = _format_percent(display_result["Termination Rate"])

    trace = [
        f"Filtered Employee_Information.csv to Snapshot Year = {snapshot_year}.",
        "Dropped duplicate Employee ID values within the selected snapshot year.",
        "Grouped employees by Department.",
        "Counted unique Employee ID values as Headcount.",
        "Counted employees where Termination? = Yes.",
        "Calculated Termination Rate = Terminated Employees / Headcount.",
        "Sorted departments by Termination Rate."
    ]

    return {
        "intent": "termination_rate_by_department",
        "skill_name": "Retention Risk Skill",
        "title": "Termination Rate by Department",
        "table": display_result,
        "formula": "Termination Rate = Number of employees with Termination? = Yes / Department Headcount.",
        "trace": trace,
        "recommendation_hint": (
            "Departments with higher termination rates should be reviewed for retention risk, workload, "
            "manager effectiveness, and career progression opportunities."
        )
    }


def calculate_department_risk_score(
    employee_info: pd.DataFrame,
    employee_leave: pd.DataFrame,
    snapshot_year: int = None,
    leave_year: int = None
):
    """
    Skill 5:
    Department Risk Scoring Skill.

    This is a transparent, rule-based scoring model.
    It is not a predictive ML model.
    """
    leave_output = calculate_leave_by_department(
        employee_info=employee_info,
        employee_leave=employee_leave,
        snapshot_year=snapshot_year,
        leave_year=leave_year
    )

    leave_df = leave_output["table"].copy()
    leave_df["Avg Leave Days per Employee"] = pd.to_numeric(
        leave_df["Avg Leave Days per Employee"],
        errors="coerce"
    ).fillna(0)

    people_metrics = (
        employee_info
        .groupby("Department", dropna=False)
        .agg(
            Headcount=("Employee ID", "nunique"),
            Terminated_Employees=("Termination?", _yes_count),
            Promotion_Rate=("Promotion?", _yes_rate),
            Salary_Adjustment_Rate=("Salary Adjustment?", _yes_rate)
        )
        .reset_index()
    )

    people_metrics = people_metrics.rename(columns={
        "Terminated_Employees": "Terminated Employees",
        "Promotion_Rate": "Promotion Rate",
        "Salary_Adjustment_Rate": "Salary Adjustment Rate"
    })

    people_metrics["Termination Rate"] = (
        people_metrics["Terminated Employees"] / people_metrics["Headcount"].replace(0, np.nan)
    ).fillna(0)

    result = people_metrics.merge(
        leave_df[["Department", "Avg Leave Days per Employee"]],
        on="Department",
        how="left"
    )

    result["Avg Leave Days per Employee"] = result["Avg Leave Days per Employee"].fillna(0)

    result["Termination Score"] = _minmax(result["Termination Rate"])
    result["Leave Score"] = _minmax(result["Avg Leave Days per Employee"])
    result["Low Promotion Score"] = 1 - _minmax(result["Promotion Rate"])
    result["Low Salary Adjustment Score"] = 1 - _minmax(result["Salary Adjustment Rate"])

    result["Risk Score"] = (
        0.40 * result["Termination Score"]
        + 0.30 * result["Leave Score"]
        + 0.20 * result["Low Promotion Score"]
        + 0.10 * result["Low Salary Adjustment Score"]
    )

    result["Risk Level"] = result["Risk Score"].apply(_risk_level)

    result = result.sort_values("Risk Score", ascending=False)

    display_cols = [
        "Department",
        "Headcount",
        "Termination Rate",
        "Avg Leave Days per Employee",
        "Promotion Rate",
        "Salary Adjustment Rate",
        "Risk Score",
        "Risk Level"
    ]

    display_result = result[display_cols].copy()
    display_result = _round_numeric(display_result)

    display_result["Termination Rate"] = _format_percent(display_result["Termination Rate"])
    display_result["Promotion Rate"] = _format_percent(display_result["Promotion Rate"])
    display_result["Salary Adjustment Rate"] = _format_percent(display_result["Salary Adjustment Rate"])

    trace = [
        f"Filtered Employee_Information.csv to Snapshot Year = {snapshot_year}.",
        f"Filtered Employee_Leave.csv to Leave Year = {leave_year}.",
        "Calculated department-level Headcount.",
        "Calculated Termination Rate by Department.",
        "Calculated Avg Leave Days per Employee by Department using approved leave records.",
        "Calculated Promotion Rate by Department.",
        "Calculated Salary Adjustment Rate by Department.",
        "Normalized Termination Rate, Avg Leave Days, Promotion Rate, and Salary Adjustment Rate using min-max scaling.",
        "Converted Promotion Rate and Salary Adjustment Rate into low-signal risk factors.",
        "Calculated Risk Score = 40% Termination Score + 30% Leave Score + 20% Low Promotion Score + 10% Low Salary Adjustment Score.",
        "Assigned Risk Level as High, Medium, or Low based on Risk Score.",
        "Sorted departments by Risk Score."
    ]

    return {
        "intent": "department_risk_score",
        "skill_name": "Department Risk Scoring Skill",
        "title": "Department Risk Score",
        "table": display_result,
        "formula": (
            "Risk Score = 40% × normalized termination rate "
            "+ 30% × normalized average leave days "
            "+ 20% × low promotion signal "
            "+ 10% × low salary adjustment signal."
        ),
        "trace": trace,
        "recommendation_hint": (
            "High-risk departments should be prioritized for HR review, manager check-ins, "
            "promotion/career progression analysis, and leave pattern investigation."
        )
    }


def get_skill_registry():
    return {
        "headcount_by_department": calculate_headcount_by_department,
        "leave_by_department": calculate_leave_by_department,
        "monthly_leave_trend": calculate_monthly_leave_trend,
        "termination_rate_by_department": calculate_termination_rate_by_department,
        "department_risk_score": calculate_department_risk_score,
    }