import pandas as pd
from config import EMPLOYEE_INFO_PATH, EMPLOYEE_LEAVE_PATH


def load_employee_information() -> pd.DataFrame:
    """
    Load and clean Employee_Information.csv.

    Important:
    Employee_Information has multiple snapshot years.
    We will create Snapshot Year from Snapshot Time and later filter to one selected year.
    """
    df = pd.read_csv(EMPLOYEE_INFO_PATH, dtype={"Employee ID": str})

    text_cols = [
        "Employee ID",
        "Gender",
        "Entity",
        "Local/Expat",
        "LOB Level",
        "Department",
        "Job Title",
        "Status",
        "Promotion?",
        "Termination?",
        "Salary Adjustment?",
    ]

    for col in text_cols:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()

    date_cols = ["Snapshot Time", "Birth Date", "Hire Date"]
    for col in date_cols:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")

    if "Snapshot Time" in df.columns:
        df["Snapshot Year"] = df["Snapshot Time"].dt.year
    else:
        df["Snapshot Year"] = pd.NA

    if "Service Years" in df.columns:
        df["Service Years"] = pd.to_numeric(df["Service Years"], errors="coerce")

    if "Age" in df.columns:
        df["Age"] = pd.to_numeric(df["Age"], errors="coerce")

    return df


def load_employee_leave() -> pd.DataFrame:
    """
    Load and clean Employee_Leave.csv.

    Important:
    Leave data has Start Date. We create Leave Year from Start Date.
    """
    df = pd.read_csv(EMPLOYEE_LEAVE_PATH, dtype={"Staff ID": str})

    text_cols = [
        "Application ID",
        "Approval Status",
        "Staff ID",
        "Leave Type",
    ]

    for col in text_cols:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()

    date_cols = ["Approval Date", "Start Date"]
    for col in date_cols:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")

    if "Start Date" in df.columns:
        df["Leave Year"] = df["Start Date"].dt.year
    else:
        df["Leave Year"] = pd.NA

    if "Length of Leave (Days)" in df.columns:
        df["Length of Leave (Days)"] = pd.to_numeric(
            df["Length of Leave (Days)"],
            errors="coerce"
        ).fillna(0)

    return df


def load_data():
    employee_info = load_employee_information()
    employee_leave = load_employee_leave()
    return employee_info, employee_leave


def filter_employee_snapshot(employee_info: pd.DataFrame, snapshot_year: int) -> pd.DataFrame:
    """
    Keep one employee snapshot year to avoid double-counting employees across snapshots.
    """
    filtered = employee_info[employee_info["Snapshot Year"] == snapshot_year].copy()

    # In case one employee appears more than once in the same snapshot, keep the last record.
    filtered = filtered.drop_duplicates(subset=["Employee ID"], keep="last")

    return filtered


def filter_leave_year(employee_leave: pd.DataFrame, leave_year: int) -> pd.DataFrame:
    """
    Keep one leave year so leave analytics aligns with the selected period.
    """
    return employee_leave[employee_leave["Leave Year"] == leave_year].copy()


def build_merged_leave_data(
    employee_info_snapshot: pd.DataFrame,
    employee_leave_year: pd.DataFrame
) -> pd.DataFrame:
    """
    Join leave records to the selected employee snapshot.
    """
    merged = employee_leave_year.merge(
        employee_info_snapshot,
        left_on="Staff ID",
        right_on="Employee ID",
        how="left"
    )

    return merged