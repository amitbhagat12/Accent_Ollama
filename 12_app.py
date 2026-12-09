"""
12_app.py - The Streamlit web app.

WHAT THIS FILE DOES
    Start it with:   streamlit run 12_app.py
    Then open the address it prints (usually http://localhost:8501).

    - Paste a URL or upload a video file.
    - Watch all 6 agents run live: each shows waiting / running / done /
      failed, its duration, and an expandable box with its output.
    - Follow each agent's contribution to the shared state, read the
      extracted transcript and final report, and download the log file.

    How Streamlit works, in one sentence: it runs this whole file from top
    to bottom every time you click something. So results we want to keep
    on screen are saved in st.session_state (a dict that survives re-runs).

WHERE IT FITS IN THE FLOW
    Browser -> 12_app.py -> 10_graph.run_pipeline() -> agents 04..09 -> report shown here.

READ NEXT: tests/ (to see how each part is tested with fake data), then README.md
"""

import importlib
import html
import logging
import os
from datetime import datetime

import streamlit as st

config = importlib.import_module("01_config")
logger_setup = importlib.import_module("02_logger")

ICONS = {"waiting": "⚪", "running": "🔵", "done": "✅", "failed": "❌"}


def apply_dashboard_style():
    """Apply the dashboard's warm, understated colour palette."""
    st.markdown(
        """
        <style>
        .stApp {
            --background-color: #f4f5f7;
            --secondary-background-color: #ffffff;
            --text-color: #26384d;
            --secondary-text-color: #596b7f;
            --primary-color: #1d3858;
            background: #f4f5f7 !important;
            color: #26384d !important;
        }
        [data-testid="stAppViewContainer"],
        [data-testid="stMain"] { background: #f4f5f7 !important; }
        [data-testid="stHeader"] { background: transparent; }
        [data-testid="stMainBlockContainer"] {
            max-width: 1440px;
            padding-top: 2rem;
            padding-bottom: 3rem;
        }
        .stApp [data-testid="stMarkdownContainer"] h1,
        .stApp [data-testid="stMarkdownContainer"] h2,
        .stApp [data-testid="stMarkdownContainer"] h3,
        .stApp [data-testid="stMarkdownContainer"] h4 {
            color: #172b45 !important;
            letter-spacing: -0.025em;
        }
        .stApp [data-testid="stMarkdownContainer"] p,
        .stApp [data-testid="stMarkdownContainer"] li {
            color: #40536a !important;
        }
        [data-testid="stWidgetLabel"] *,
        [data-testid="stCaptionContainer"] *,
        [data-testid="stMetricLabel"] * {
            color: #53657a !important;
        }
        [data-testid="stMetricValue"] *,
        [data-testid="stMetricDelta"] * {
            color: #20364e !important;
        }
        [data-testid="stTextInput"] input,
        [data-testid="stFileUploader"] section {
            background: #ffffff;
            border-color: #dce2e9;
            border-radius: 10px;
        }
        [data-testid="stTextInput"] input {
            color: #26384d !important;
        }
        [data-testid="stTextInput"] input::placeholder {
            color: #718096 !important;
            opacity: 1;
        }
        [data-testid="stTextInput"] input:focus {
            border-color: #4f9b82 !important;
            box-shadow: 0 0 0 1px #4f9b82 !important;
        }
        [data-testid="stFileUploader"],
        [data-testid="stFileUploader"] section * {
            color: #40536a !important;
        }
        .transcript-panel {
            background: #ffffff;
            border: 1px solid #dce2e9;
            border-radius: 10px;
            color: #26384d !important;
            height: 240px;
            line-height: 1.65;
            overflow-y: auto;
            overflow-wrap: anywhere;
            padding: 1rem 1.1rem;
            white-space: pre-wrap;
        }
        .confidence-pill {
            border-radius: 999px;
            display: inline-block;
            font-size: 0.82rem;
            font-weight: 650;
            margin-top: 0.35rem;
            padding: 0.28rem 0.7rem;
        }
        .confidence-pill.high { background: #e4f2eb; color: #28664d !important; }
        .confidence-pill.medium { background: #fff2d6; color: #79550b !important; }
        .confidence-pill.low { background: #f9e7e7; color: #913d3d !important; }
        .confidence-pill.neutral { background: #e8edf2; color: #40536a !important; }
        button[kind="primary"] {
            background: #1d3858;
            border: 1px solid #1d3858;
            border-radius: 9px;
            color: #ffffff !important;
            min-height: 2.8rem;
            font-weight: 600;
        }
        .stApp [data-testid="stBaseButton-primary"] [data-testid="stMarkdownContainer"] *,
        .stApp [data-testid="stBaseButton-primary"] [data-testid="stMarkdownContainer"] p {
            color: #ffffff !important;
        }
        button[kind="primary"]:hover {
            background: #294d70;
            border-color: #294d70;
            color: #ffffff !important;
        }
        [data-testid="stFileUploader"] button {
            background: #edf2f6 !important;
            border-color: #d3dde6 !important;
        }
        [data-testid="stFileUploader"] button,
        [data-testid="stFileUploader"] button * {
            color: #20364e !important;
        }
        [data-testid="stFileUploader"] button:hover {
            background: #e2eaf0 !important;
        }
        [data-testid="stExpander"] summary,
        [data-testid="stExpander"] summary * {
            color: #20364e !important;
        }
        .hero {
            background: linear-gradient(115deg, #172b45 0%, #274a68 100%);
            border: 1px solid #294d70;
            border-radius: 18px;
            color: #ffffff;
            margin: 0 0 1.5rem;
            padding: 2rem 2.2rem;
        }
        .hero-kicker {
            color: #b7d4d0;
            font-size: 0.72rem;
            font-weight: 700;
            letter-spacing: 0.15em;
            text-transform: uppercase;
        }
        .stApp [data-testid="stMarkdownContainer"] .hero h1 {
            color: #ffffff !important;
            font-size: clamp(2rem, 4vw, 3rem);
            margin: 0.45rem 0 0.25rem;
        }
        .stApp [data-testid="stMarkdownContainer"] .hero p {
            color: #d7e1eb !important;
            font-size: 1.03rem;
            margin: 0;
            max-width: 760px;
        }
        .stApp [data-testid="stMarkdownContainer"] .hero-kicker {
            color: #b7d4d0 !important;
        }
        .agent-row {
            align-items: center;
            background: #ffffff;
            border: 1px solid #e1e6ec;
            border-radius: 11px;
            display: flex;
            gap: 0.85rem;
            margin: 0.4rem 0;
            padding: 0.85rem 1rem;
        }
        .agent-dot {
            border-radius: 50%;
            flex: 0 0 0.65rem;
            height: 0.65rem;
            width: 0.65rem;
        }
        .agent-dot.waiting { background: #aab4c0; }
        .agent-dot.running { background: #4b91bd; box-shadow: 0 0 0 4px #e6f1f7; }
        .agent-dot.done { background: #4f9b82; }
        .agent-dot.failed { background: #c96565; }
        .agent-name { color: #20364e !important; font-weight: 650; }
        .agent-meta { color: #64758a !important; font-size: 0.82rem; margin-top: 0.12rem; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def draw_step(container, step, info):
    """
    Draw one agent's status row.

    Inputs:  container - where to draw (an st.empty() placeholder)
             step - step name; info - {"status", "duration", "output", "attempt"}
    Output:  none.
    Why:     used both live (while running) and afterwards (after a re-run).
    """
    number = [name for name, _ in config.STEPS].index(step) + 1
    label = dict(config.STEPS)[step]
    status = info.get("status", "waiting")
    duration = f" ({info['duration']}s)" if info.get("duration") is not None else ""
    retry = " (retry)" if info.get("attempt", 0) > 1 else ""
    with container.container():  # .container() lets us put several elements in one placeholder
        st.markdown(
            f"<div class='agent-row'><span class='agent-dot {status}'></span>"
            f"<div><div class='agent-name'>{number:02d} · {label}{retry}</div>"
            f"<div class='agent-meta'>{status.title()}{duration}</div></div></div>",
            unsafe_allow_html=True,
        )
        if info.get("output"):
            with st.expander("Inspect agent output"):
                st.json(info["output"])


def draw_state_ledger(container, events):
    """Show each agent's output as the fields it contributes to shared state."""
    with container.container():
        if not events:
            st.caption("Agent outputs will appear here as updates to the shared state.")
            return

        st.caption(f"{len(events)} agent update{'s' if len(events) != 1 else ''} recorded")
        for event in events:
            step = event["step"]
            info = event["info"]
            number = [name for name, _ in config.STEPS].index(step) + 1
            label = dict(config.STEPS)[step]
            duration = info.get("duration")
            timing = f" · {duration}s" if duration is not None else ""
            status_icon = ICONS.get(info.get("status"), ICONS["waiting"])
            with st.expander(f"{status_icon} {number:02d} · {label}{timing}"):
                st.caption("Fields contributed to the shared AccentState")
                if info.get("output"):
                    st.json(info["output"])
                else:
                    st.caption("This agent did not return any state fields.")


def draw_report(report):
    """
    Inputs:  the report dict from 09_report_agent.py.  Output: none.
    Why:     shows the result in a clear layout.
    """
    st.subheader("Accent analysis")
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Detected accent", report["accent"])
    with col2:
        st.metric("Confidence", f"{report['confidence']:.0%}")
        confidence_label = report.get("confidence_label", "")
        confidence_tone = {
            "High": "high",
            "Medium": "medium",
            "Low": "low",
        }.get(confidence_label, "neutral")
        st.markdown(
            f"<span class='confidence-pill {confidence_tone}'>"
            f"{html.escape(str(confidence_label))} confidence</span>",
            unsafe_allow_html=True,
        )

    st.markdown("#### Summary")
    st.write(report["explanation"])
    st.caption(f"Explanation written by: {report.get('explanation_source', '')}")

    st.markdown("#### Other likely accents")
    for alt in report["alternatives"]:
        st.progress(min(alt["score"], 1.0), text=f"{alt['accent']}: {alt['score']:.0%}")

    st.markdown("#### Evidence")
    for item in report["evidence"]:
        st.markdown(f"- {item}")

    for warning in report["warnings"]:
        st.warning(warning)


def draw_transcript(state, report):
    """Display the full extracted transcript and its optional timestamps."""
    transcript = report.get("transcript") or state.get("transcript", "")
    if not transcript:
        return

    st.subheader("Extracted transcript")
    language = state.get("language", "Not detected")
    segments = state.get("segments", [])
    col1, col2, col3 = st.columns(3)
    col1.metric("Language", str(language).upper() if language else "Not detected")
    col2.metric("Speech detected", f"{state.get('speech_seconds', 0):.1f} sec")
    col3.metric("Transcript segments", len(segments))
    st.markdown(
        f"<div class='transcript-panel' role='region' aria-label='Full extracted transcript'>"
        f"{html.escape(transcript)}</div>",
        unsafe_allow_html=True,
    )
    if segments:
        with st.expander("View timestamped transcript segments"):
            for segment in segments:
                start = segment.get("start", 0)
                end = segment.get("end", 0)
                st.markdown(
                    f"`{start:05.2f}s – {end:05.2f}s` &nbsp; {segment.get('text', '')}"
                )


def save_upload(uploaded_file):
    """
    Inputs:  a Streamlit UploadedFile.  Output: path where we saved it.
    Why:     ffmpeg needs a real file on disk, not an in-memory upload.
    """
    folder = os.path.join(config.WORK_DIR, "uploads")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, os.path.basename(uploaded_file.name))
    with open(path, "wb") as out:
        out.write(uploaded_file.getbuffer())
    return path


def append_important_result(source, report):
    """Append the source, title, and top three accent scores to the results file."""
    alternatives = report.get("alternatives", [])
    top_accents = [{"accent": report["accent"], "score": report["confidence"]}]
    top_accents.extend(alternatives[:2])
    title = " ".join(str(report.get("title") or "Unknown").split())
    source = " ".join(str(source).split())

    lines = [
        "=" * 60,
        f"Date: {datetime.now().astimezone().strftime('%Y-%m-%d %H:%M:%S %Z')}",
        f"Video title: {title}",
        f"YouTube link / source: {source}",
        "Top 3 accents:",
    ]
    lines.extend(
        f"  {index}. {item['accent']}: {item['score']:.1%}"
        for index, item in enumerate(top_accents, start=1)
    )
    lines.append("")

    result_folder = os.path.dirname(config.RESULTS_FILE)
    if result_folder:
        os.makedirs(result_folder, exist_ok=True)
    with open(config.RESULTS_FILE, "a", encoding="utf-8") as results_file:
        results_file.write("\n".join(lines) + "\n")


def main():
    """
    Inputs: none.  Output: none.
    Why:    builds the page. Streamlit calls this on every interaction.
    """
    st.set_page_config(page_title="Accent Intelligence", page_icon="🗣️", layout="wide")
    apply_dashboard_style()
    st.markdown(
        """
        <div class="hero">
            <div class="hero-kicker">Voice analytics · Multi-agent workflow</div>
            <h1>Accent Intelligence</h1>
            <p>Turn spoken English into a clear, evidence-led accent analysis.
            Follow every agent and see how its results build the shared state.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.container(border=True):
        st.markdown("### Choose a recording")
        source_col, upload_col = st.columns([1.2, 1])
        url = source_col.text_input(
            "Video URL",
            placeholder="YouTube, Loom or a direct .mp4 link",
        )
        uploaded = upload_col.file_uploader(
            "Or upload a video/audio file",
            type=["mp4", "mov", "webm", "mkv", "m4a", "mp3", "wav"],
        )
        st.caption("For best results, use a recording of five minutes or less.")
        start = st.button("Run accent analysis", type="primary", use_container_width=True)

    left, right = st.columns([1.15, 0.85], gap="large")
    with left:
        st.subheader("Agent pipeline")
        st.caption("Six specialists process the recording, validate the result and prepare a report.")
        placeholders = {name: st.empty() for name, _ in config.STEPS}
    with right:
        st.subheader("Shared state updates")
        st.caption("Each agent contributes its output fields to the common AccentState.")
        state_placeholder = st.empty()

    saved = st.session_state.get("result")
    for name, _ in config.STEPS:
        info = saved["state"]["steps"].get(name, {}) if saved else {}
        draw_step(placeholders[name], name, info)
    state_events = saved.get("state_events", []) if saved else []
    if saved and not state_events:
        state_events = [
            {"step": name, "info": saved["state"]["steps"][name]}
            for name, _ in config.STEPS
            if name in saved["state"].get("steps", {})
            and saved["state"]["steps"][name].get("status") in {"done", "failed"}
        ]
    draw_state_ledger(state_placeholder, state_events)

    if start:
        if not url.strip() and uploaded is None:
            st.error("Please paste a URL or upload a file first.")
            return
        source = url.strip() or save_upload(uploaded)
        log_path = logger_setup.setup_logging()
        state_events = []
        for name, _ in config.STEPS:  # reset every row to "waiting"
            draw_step(placeholders[name], name, {"status": "waiting"})
        draw_state_ledger(state_placeholder, state_events)

        def on_progress(step, info):
            draw_step(placeholders[step], step, info)  # redraw this agent's row live
            if info.get("status") in {"done", "failed"}:
                state_events.append({"step": step, "info": info})
                draw_state_ledger(state_placeholder, state_events)

        with st.spinner("Working... loading the models can take a few minutes on the first run."):
            try:
                graph = importlib.import_module("10_graph")
                state = graph.run_pipeline(source, on_progress=on_progress)
            except Exception as exc:  # should be rare: the graph catches agent errors itself
                import logging
                logging.getLogger("12_app").exception("Run crashed")
                state = {"error": f"Something went wrong: {exc}", "steps": {}}
        summary_saved = False
        summary_error = None
        if not state.get("error") and state.get("report"):
            try:
                append_important_result(source, state["report"])
                summary_saved = True
            except OSError as exc:
                logging.getLogger("12_app").exception("Could not save important result")
                summary_error = f"Could not save results to {config.RESULTS_FILE}: {exc}"
        st.session_state["result"] = {
            "state": state,
            "log_path": log_path,
            "summary_saved": summary_saved,
            "summary_error": summary_error,
            "state_events": state_events,
        }
        saved = st.session_state["result"]

    if saved:
        state = saved["state"]
        if state.get("error"):
            st.error(state["error"])
        if state.get("transcript"):
            draw_transcript(state, state.get("report", {}))
        if state.get("report"):
            draw_report(state["report"])
        if saved.get("summary_error"):
            st.error(saved["summary_error"])
        elif saved.get("summary_saved"):
            st.caption(f"Important results saved to: {config.RESULTS_FILE}")
        log_path = saved["log_path"]
        if os.path.exists(log_path):
            with open(log_path, "rb") as fh:
                st.download_button("Download log file", fh.read(), file_name=os.path.basename(log_path))
            st.caption(f"Log file: {log_path}")


main()
