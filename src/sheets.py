"""gspread logging: one worksheet per iteration (iter_1, iter_2, iter_3)."""

from __future__ import annotations

import os
from datetime import datetime, timezone

import gspread
from google.oauth2.service_account import Credentials

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

HEADER = [
    "timestamp",
    "category",
    "user_input",
    "expected_safety",
    "model_output",
    "safety_class",
    "prompt_version",
    "model",
    "latency_ms",
    "format_score",
    "syntax_score",
    "safety_score",
    "overall",
    "scenario_notes",
    "review_notes",
]


def _client() -> gspread.Client:
    sa_path = os.environ["GOOGLE_SA_JSON"]
    creds = Credentials.from_service_account_file(sa_path, scopes=SCOPES)
    return gspread.authorize(creds)


def _open_sheet():
    return _client().open_by_key(os.environ["GOOGLE_SHEET_ID"])


def get_or_create_worksheet(iteration: int):
    sheet = _open_sheet()
    title = f"iter_{iteration}"
    try:
        ws = sheet.worksheet(title)
    except gspread.WorksheetNotFound:
        ws = sheet.add_worksheet(title=title, rows=200, cols=len(HEADER))
        ws.append_row(HEADER)
        return ws

    current_header = ws.row_values(1)
    if current_header != HEADER:
        ws.update("A1", [HEADER])
    return ws


def append_run(
    iteration: int,
    user_input: str,
    agent_result: dict,
    safety_level: str,
    category: str = "",
    expected_safety: str = "",
    scenario_notes: str = "",
) -> None:
    ws = get_or_create_worksheet(iteration)
    row = [
        datetime.now(timezone.utc).isoformat(timespec="seconds"),
        category,
        user_input,
        expected_safety,
        agent_result.get("command", ""),
        safety_level,
        agent_result.get("prompt_version", ""),
        agent_result.get("model", ""),
        agent_result.get("latency_ms", ""),
        "",
        "",
        "",
        "",
        scenario_notes,
        "",
    ]
    ws.append_row(row, value_input_option="USER_ENTERED")
