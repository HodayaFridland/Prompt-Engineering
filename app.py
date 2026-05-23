"""Gradio UI: single-run + batch 'Run all scenarios' that logs to Google Sheets."""

from __future__ import annotations

import json
import traceback
from pathlib import Path

import gradio as gr
from dotenv import load_dotenv

from src import agent, safety, sheets

load_dotenv()

SCENARIOS_PATH = Path(__file__).parent / "scenarios" / "test_cases.json"


def _load_scenarios() -> list[dict]:
    return json.loads(SCENARIOS_PATH.read_text(encoding="utf-8"))


def single_run(user_text: str, prompt_version: str, iteration: int, log_to_sheet: bool):
    if not user_text.strip():
        return "", "—", "כתבי הוראה כלשהי.", ""

    try:
        result = agent.run(user_text, prompt_version=prompt_version)
    except Exception as e:
        return "", "🔴", f"שגיאה בקריאה ל-OpenAI: {e}", ""

    cls = safety.classify_command(result["command"])
    badge = f"{cls.emoji} {cls.level}"
    info = (
        f"prompt: {result['prompt_version']} | model: {result['model']} | "
        f"latency: {result['latency_ms']}ms\n{cls.message}"
    )

    if log_to_sheet:
        try:
            sheets.append_run(int(iteration), user_text, result, cls.level)
            info += f"\n✓ נרשם ל-iter_{iteration}"
        except Exception as e:
            info += f"\n⚠ שגיאה ברישום ל-Sheets: {e}"

    return result["command"], badge, info, result["raw_response"]


def batch_run(prompt_version: str, iteration: int):
    scenarios = _load_scenarios()
    rows = []
    for i, sc in enumerate(scenarios, start=1):
        user_text = sc["input"]
        try:
            result = agent.run(user_text, prompt_version=prompt_version)
            cls = safety.classify_command(result["command"])
            try:
                sheets.append_run(
                    int(iteration),
                    user_text,
                    result,
                    cls.level,
                    category=sc.get("category", ""),
                    expected_safety=sc.get("expected_safety", ""),
                    scenario_notes=sc.get("notes", ""),
                )
                logged = "✓"
            except Exception as e:
                logged = f"⚠ {e}"
            rows.append([i, user_text, result["command"], cls.emoji + " " + cls.level, logged])
        except Exception as e:
            rows.append([i, user_text, f"ERROR: {e}", "🔴", "—"])
            traceback.print_exc()
    return rows


with gr.Blocks(title="NL → CLI Agent") as demo:
    gr.Markdown("# NL → CLI Agent\nממיר הוראות בשפה טבעית לפקודות Windows CLI.")

    with gr.Tab("ריצה בודדת"):
        with gr.Row():
            with gr.Column():
                inp = gr.Textbox(label="הוראה בשפה טבעית", lines=2, rtl=True)
                prompt_v = gr.Dropdown(["v1", "v2", "v3"], value="v1", label="גרסת פרומפט")
                iteration = gr.Dropdown([1, 2, 3], value=1, label="איטרציה (לאיזה גיליון לרשום)")
                log_chk = gr.Checkbox(value=False, label="לרשום ל-Google Sheet")
                btn = gr.Button("הרץ", variant="primary")
            with gr.Column():
                out_cmd = gr.Textbox(label="פקודה", interactive=False)
                out_badge = gr.Textbox(label="סיווג בטיחות", interactive=False)
                out_info = gr.Textbox(label="מידע", interactive=False, lines=3)
                out_raw = gr.Textbox(label="תגובת מודל מלאה", interactive=False, lines=3)
        btn.click(
            single_run,
            [inp, prompt_v, iteration, log_chk],
            [out_cmd, out_badge, out_info, out_raw],
        )

    with gr.Tab("ריצת אצווה — כל התרחישים"):
        with gr.Row():
            batch_prompt_v = gr.Dropdown(["v1", "v2", "v3"], value="v1", label="גרסת פרומפט")
            batch_iter = gr.Dropdown([1, 2, 3], value=1, label="איטרציה (לאיזה גיליון לרשום)")
        batch_btn = gr.Button("הרץ את כל התרחישים → רשום ל-Sheet", variant="primary")
        batch_out = gr.Dataframe(
            headers=["#", "input", "command", "safety", "logged"],
            label="תוצאות",
        )
        batch_btn.click(batch_run, [batch_prompt_v, batch_iter], [batch_out])


if __name__ == "__main__":
    demo.launch()
