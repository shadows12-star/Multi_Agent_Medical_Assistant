"""Medora AI — Streamlit frontend for the existing medical agent project."""
import asyncio
import os
import sqlite3
import time
from contextlib import closing
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
DB_DIR = ROOT / "databases"
load_dotenv(ROOT / ".env")

DATASETS = {
    "Heart disease": ("heart_disease.db", "heart_disease", "Cardiovascular measurements and classification"),
    "Cancer": ("cancer.db", "cancer", "Recorded risk factors and diagnosis labels"),
    "Diabetes": ("diabetes.db", "diabetes", "Recorded features and diabetes classification"),
}
TOOLS = {
    "HeartDiseaseDBTool": "Heart disease database",
    "CancerDBTool": "Cancer database",
    "DiabetesDBTool": "Diabetes database",
    "MedicalWebSearchTool": "Medical web search",
}
SUGGESTIONS = [
    ("Heart disease insights", "What is the average cholesterol level in the heart disease dataset?"),
    ("Cancer research", "What is the average BMI of records with a positive cancer diagnosis?"),
    ("Diabetes statistics", "How many records in the diabetes dataset have a positive classification?"),
    ("Medical knowledge", "What are the common symptoms of diabetes?"),
]

st.set_page_config(page_title="Medora AI | Medical Intelligence", page_icon="✚", layout="wide", initial_sidebar_state="expanded")

CSS = """
<style>
.stApp {background:#F4F7F8; color:#17343E;}
[data-testid="stHeader"] {background:rgba(244,247,248,.88);}
[data-testid="stMainBlockContainer"], .block-container {max-width:1120px; padding-top:2.2rem; padding-bottom:2rem;}
[data-testid="stSidebar"] {background:#102B36; border-right:1px solid #193D48;}
[data-testid="stSidebar"] .stMarkdown, [data-testid="stSidebar"] .stCaption, [data-testid="stSidebar"] label,
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {color:#D5E5E8;}
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {color:#A5C1C9; font-size:.76rem; font-weight:700; letter-spacing:.1em; text-transform:uppercase;}
[data-testid="stSidebar"] [role="radiogroup"] label {padding:.45rem .25rem;}
[data-testid="stSidebar"] hr {border-color:#31515C;}
[data-testid="stSidebar"] button[kind="primary"] {background:#087F70; color:white; border:1px solid #38B6A0;}
[data-testid="stSidebar"] button:not([kind="primary"]) {background:#1B3B47; color:#E1F0F2; border:1px solid #345661;}
[data-testid="stSidebar"] button:not([kind="primary"]) p {color:#E1F0F2;}
.brand {display:flex; align-items:center; gap:12px; margin:4px 0 24px;}
.brand-icon {width:40px;height:40px;border-radius:13px;background:#25B69B;display:grid;place-items:center;flex-shrink:0;}
.brand-name {font-size:1.65rem; line-height:1; letter-spacing:-.07em; color:white; font-weight:800;}
.brand-sub {font-size:.62rem; letter-spacing:.12em; color:#A6C4CC; margin-top:6px;}
.sidebar-label {font-size:.68rem;color:#92B3BD;font-weight:700;letter-spacing:.12em;margin:1.3rem 0 .65rem;}
.tool-line {display:flex;align-items:center;gap:9px;color:#CFE3E7;font-size:.87rem;padding:6px 0;}
.tool-dot {width:7px;height:7px;border-radius:50%;background:#47C9AA;flex-shrink:0;}
.breadcrumb {font-size:.7rem;letter-spacing:.12em;color:#607E88;font-weight:700;text-transform:uppercase;margin-bottom:14px;}
.hero {position:relative;overflow:hidden;background:linear-gradient(115deg,#DCEFE9,#EDF7F4);border:1px solid #CFE5DF;border-radius:22px;padding:32px 34px;margin-bottom:18px;}
.hero-inner {position:relative;z-index:1;max-width:660px;}
.hero-kicker {font-size:.7rem;letter-spacing:.14em;font-weight:800;color:#087F70;margin-bottom:12px;}
.hero h1 {font-size:clamp(1.8rem,3.6vw,3.0rem);line-height:1.1;letter-spacing:-.05em;color:#173D43;margin:0 0 12px;font-weight:750;}
.hero p {font-size:1rem;color:#486B70;line-height:1.65;margin:0;max-width:530px;}
.hero-art {position:absolute;right:-22px;top:50%;transform:translateY(-50%);width:255px;height:255px;opacity:.35;pointer-events:none;}
.metric-card {background:#fff;border:1px solid #DDE8EB;border-radius:15px;padding:17px 19px;min-height:105px;box-shadow:0 3px 10px #183E4905;}
.metric-label {font-size:.77rem;font-weight:650;color:#607E88;}
.metric-value {font-size:1.9rem;line-height:1.2;letter-spacing:-.05em;font-weight:750;color:#163B45;margin:5px 0 2px;}
.metric-note {font-size:.69rem;color:#657F87;}
.section-title {font-size:1.15rem;font-weight:750;letter-spacing:-.025em;margin:1.25rem 0 .25rem;color:#17343E;}
.section-sub {font-size:.85rem;color:#627E87;margin:0 0 .75rem;}
.stButton > button, .stDownloadButton > button {border-radius:12px;min-height:44px;transition:background .15s,border-color .15s;}
[data-testid="stMain"] .stButton > button:not([kind="primary"]) {background:#fff;border:1px solid #D7E5E7;color:#17343E;}
[data-testid="stMain"] .stButton > button:hover {border-color:#087F70;color:#087F70;background:#F0F9F6;}
.stButton > button:focus-visible, .stDownloadButton > button:focus-visible {outline:2px solid #087F70;outline-offset:2px;}
[data-testid="stChatMessage"] {background:#FFFFFF;border:1px solid #DFE9EB;border-radius:15px;padding:1rem;margin:.6rem 0;}
[data-testid="stChatInput"] {border-radius:15px;}
[data-testid="stDataFrame"] {border-radius:12px;overflow:hidden;}
.footer-note {font-size:.75rem;color:#607E88;line-height:1.5;border-top:1px solid #DAE5E8;padding-top:12px;margin-top:18px;}
@media(max-width:720px){.hero{padding:23px 20px}.hero-art{opacity:.14;width:170px}.metric-card{padding:12px;min-height:88px}.metric-value{font-size:1.45rem}}
@media(prefers-reduced-motion:reduce){*{transition:none!important}}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


def read_frame(db_file, query, params=()):
    """Read a generated local SQLite DB without allowing writes."""
    path = (DB_DIR / db_file).resolve()
    if not path.is_file():
        raise FileNotFoundError(path.name)
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as conn:
        conn.execute("PRAGMA query_only = ON")
        return pd.read_sql_query(query, conn, params=params)


@st.cache_data(ttl=30, show_spinner=False)
def dataset_metadata():
    rows = []
    for label, (filename, table, _) in DATASETS.items():
        try:
            count = int(read_frame(filename, f'SELECT COUNT(*) AS n FROM "{table}"').iloc[0, 0])
            columns = len(read_frame(filename, f'PRAGMA table_info("{table}")'))
            rows.append({"Dataset": label, "Records": count, "Columns": columns, "Status": "Available"})
        except (FileNotFoundError, sqlite3.Error, pd.errors.DatabaseError):
            rows.append({"Dataset": label, "Records": None, "Columns": None, "Status": "Unavailable"})
    return rows


def reset_chat():
    st.session_state.messages = []
    st.session_state.pending_question = None
    st.session_state.page = "AI Research Assistant"


def set_question(question):
    st.session_state.pending_question = question


async def run_medical_agent(history):
    """Use the existing agent instructions/tools with a fresh Groq async client.

    The client is scoped to this event loop to avoid reuse across Streamlit reruns.
    Only recent user/assistant text is replayed, not provider-specific tool objects.
    """
    from agents import Runner, OpenAIChatCompletionsModel
    from openai import AsyncOpenAI
    from main_agent import medical_agent
    from config import GROQ_API_KEY, GROQ_MODEL

    async with AsyncOpenAI(api_key=GROQ_API_KEY, base_url="https://api.groq.com/openai/v1", timeout=60.0, max_retries=1) as client:
        model = OpenAIChatCompletionsModel(model=GROQ_MODEL, openai_client=client)
        agent = medical_agent.clone(model=model)
        result = await Runner.run(agent, history, max_turns=12)
        calls = []
        for item in result.new_items:
            if item.type == "tool_call_item":
                raw = item.raw_item
                name = raw.get("name") if isinstance(raw, dict) else getattr(raw, "name", None)
                call_id = raw.get("call_id") if isinstance(raw, dict) else getattr(raw, "call_id", None)
                if name:
                    calls.append({"name": str(name), "id": call_id, "output": None})
            elif item.type == "tool_call_output_item":
                raw = item.raw_item
                call_id = raw.get("call_id") if isinstance(raw, dict) else getattr(raw, "call_id", None)
                for call in reversed(calls):
                    if call_id is not None and call["id"] == call_id:
                        call["output"] = str(item.output)[:12000]
                        break
        return str(result.final_output), calls


def metric_card(label, value, note):
    # All values supplied here are static labels or locally computed integers.
    st.markdown(f'<div class="metric-card"><div class="metric-label">{label}</div><div class="metric-value">{value}</div><div class="metric-note">{note}</div></div>', unsafe_allow_html=True)


def show_activity(message):
    calls = message.get("calls", [])
    elapsed = message.get("elapsed")
    if elapsed is not None:
        st.caption(f"{len(calls)} tool call(s) · {elapsed:.1f}s · Groq inference")
    if calls:
        with st.expander("Inspect tool activity and evidence"):
            for i, call in enumerate(calls, 1):
                st.markdown(f"**{i}. {TOOLS.get(call['name'], call['name'])}**")
                if call["output"] is not None:
                    st.code(call["output"], language="text")
                else:
                    st.caption("No matching tool output was captured.")
    elif elapsed is not None:
        st.warning("No tool call was recorded. Verify factual claims before relying on this response.")


def transcript():
    parts = ["# Medora AI — Research conversation", "Educational use only; verify sources and dataset limitations."]
    for msg in st.session_state.messages:
        parts.append(f"## {msg['role'].title()}\n{msg['content']}")
        if msg.get("calls"):
            parts.append("Tools: " + ", ".join(c["name"] for c in msg["calls"]))
    return "\n\n".join(parts)


if "messages" not in st.session_state:
    st.session_state.messages = []
if "page" not in st.session_state:
    st.session_state.page = "AI Research Assistant"
if "pending_question" not in st.session_state:
    st.session_state.pending_question = None

metadata = dataset_metadata()
available = sum(row["Status"] == "Available" for row in metadata)
total = sum(row["Records"] or 0 for row in metadata)

with st.sidebar:
    st.markdown('''<div class="brand"><div class="brand-icon"><svg width="26" height="26" viewBox="0 0 26 26"><path d="M2 13h6l4-9 5 17 3-8h4" stroke="white" stroke-width="2" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg></div><div><div class="brand-name">medora.</div><div class="brand-sub">MEDICAL INTELLIGENCE</div></div></div>''', unsafe_allow_html=True)
    st.button("＋ New conversation", type="primary", use_container_width=True, on_click=reset_chat)
    st.radio("Workspace", ["AI Research Assistant", "Dataset Explorer", "System Overview"], key="page")
    st.markdown('<div class="sidebar-label">REGISTERED TOOL DESIGN</div>', unsafe_allow_html=True)
    for tool in TOOLS.values():
        st.markdown(f'<div class="tool-line"><span class="tool-dot"></span>{tool}</div>', unsafe_allow_html=True)
    st.divider()
    st.caption("MODEL PROVIDER · GROQ")
    st.write(os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"))
    st.caption(f"Local databases: {available}/3 available")
    st.caption("API keys: " + ("Groq configured" if os.getenv("GROQ_API_KEY") else "Groq missing") + " · " + ("Tavily configured" if os.getenv("TAVILY_API_KEY") else "Tavily missing"))
    if st.session_state.messages:
        st.download_button("Export conversation", transcript(), "medora-conversation.md", "text/markdown", use_container_width=True)
    st.caption("Educational research • No clinical diagnosis")

page = st.session_state.page
st.markdown(f'<div class="breadcrumb">WORKSPACE / {page.upper()}</div>', unsafe_allow_html=True)

if page == "AI Research Assistant":
    if not st.session_state.messages:
        st.markdown('''<div class="hero"><svg class="hero-art" viewBox="0 0 250 250"><circle cx="125" cy="125" r="110" fill="#9BD8C9"/><circle cx="125" cy="125" r="84" fill="none" stroke="#67C1AE" stroke-width="2"/><circle cx="125" cy="125" r="57" fill="none" stroke="#67C1AE" stroke-width="2"/><path d="M25 125h60l19-48 26 95 21-47h75" fill="none" stroke="#098E79" stroke-width="5" stroke-linejoin="round" stroke-linecap="round"/></svg><div class="hero-inner"><div class="hero-kicker">YOUR AI RESEARCH COMPANION</div><h1>Intelligence meets medicine.</h1><p>Explore medical datasets, uncover meaningful insights, and investigate medical questions with AI-powered SQL and trusted web sources.</p></div></div>''', unsafe_allow_html=True)
        c1, c2, c3 = st.columns(3)
        with c1: metric_card("Local datasets", f"{available:02d} / 03", "Available SQLite databases")
        with c2: metric_card("Accessible records", f"{total:,}", "Rows across available datasets")
        with c3: metric_card("Specialized tools", "04", "Three SQL tools + web search")
        st.markdown('<div class="section-title">Start exploring</div><div class="section-sub">Choose a research question or start your own conversation.</div>', unsafe_allow_html=True)
        for start in range(0, len(SUGGESTIONS), 2):
            cols = st.columns(2)
            for col, (title, question) in zip(cols, SUGGESTIONS[start:start+2]):
                with col:
                    st.button(f"{title}\n\n{question}", key=f"suggest_{title}", use_container_width=True, on_click=set_question, args=(question,))
    else:
        st.subheader("Research conversation")
        st.caption("Follow-up context uses the recent messages in this session.")

    if available < 3:
        st.info("Some databases are unavailable. Run create_databases.py and check the Dataset Explorer. Web search may still work.")

    for message in st.session_state.messages:
        with st.chat_message(message["role"], avatar="✚" if message["role"] == "assistant" else None):
            st.markdown(message["content"])
            if message["role"] == "assistant":
                show_activity(message)

    st.markdown('<div class="footer-note">Research and educational use only. Do not enter identifiable patient data. Dataset statistics are not population estimates; this tool does not provide clinical advice.</div>', unsafe_allow_html=True)
    typed = st.chat_input("Ask about a medical dataset or general medical knowledge…", max_chars=2000)
    prompt = typed or st.session_state.pending_question
    st.session_state.pending_question = None
    if prompt and prompt.strip():
        prompt = prompt.strip()
        if not os.getenv("GROQ_API_KEY"):
            st.error("GROQ_API_KEY is missing. Configure your .env file and restart the app.")
        else:
            st.session_state.messages.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)
            with st.chat_message("assistant", avatar="✚"):
                started = time.perf_counter()
                with st.status("Researching your question…", expanded=True) as status:
                    st.write("Connecting to the medical agent and its tools.")
                    try:
                        # Keep a bounded text history to reduce free-tier token usage.
                        prior = [m for m in st.session_state.messages[:-1] if not m.get("error")]
                        history = [{"role": m["role"], "content": m["content"][:4000]} for m in prior[-4:]]
                        history.append({"role": "user", "content": prompt})
                        answer, calls = asyncio.run(run_medical_agent(history))
                        status.update(label="Research completed", state="complete", expanded=False)
                        msg = {"role": "assistant", "content": answer, "calls": calls, "elapsed": time.perf_counter()-started}
                    except Exception as exc:
                        status.update(label="Research could not be completed", state="error", expanded=False)
                        error_type = type(exc).__name__
                        msg = {"role": "assistant", "content": f"The agent could not complete this request ({error_type}). Check API configuration, Groq usage limits, database files and the terminal logs, then try again.", "error": True}
                st.session_state.messages.append(msg)
            st.rerun()

elif page == "Dataset Explorer":
    st.title("Dataset explorer")
    st.caption("Inspect local database contents without invoking an AI model or consuming API credits.")
    left, right = st.columns([4,1])
    with left:
        label = st.selectbox("Medical dataset", list(DATASETS))
    with right:
        if st.button("Refresh metadata", use_container_width=True):
            dataset_metadata.clear()
            st.rerun()
    filename, table, description = DATASETS[label]
    st.caption(description)
    item = next(m for m in metadata if m["Dataset"] == label)
    if item["Status"] != "Available":
        st.warning(f"{filename} or its expected table is unavailable. Run python create_databases.py from the project root.")
    else:
        a, b, c = st.columns(3)
        with a: metric_card("Records", f"{item['Records']:,}", "Stored rows, not unique patients")
        with b: metric_card("Columns", str(item["Columns"]), "Recorded attributes")
        with c: metric_card("Access", "Read-only", "SQLite query-only connection")
        tab1, tab2, tab3 = st.tabs(["Records", "Schema", "Data quality"])
        with tab1:
            limit = st.select_slider("Preview rows", options=[10,25,50,100,250], value=25)
            preview = read_frame(filename, f'SELECT * FROM "{table}" LIMIT ?', (limit,))
            st.dataframe(preview, use_container_width=True, hide_index=True)
            st.download_button("Download preview CSV", preview.to_csv(index=False), f"{table}-preview.csv", "text/csv")
        with tab2:
            schema = read_frame(filename, f'PRAGMA table_info("{table}")')
            st.dataframe(schema[["name","type","notnull","pk"]].rename(columns={"name":"Column","type":"SQLite type","notnull":"NOT NULL flag","pk":"Primary key flag"}), use_container_width=True, hide_index=True)
        with tab3:
            # The assignment uses small public CSVs; bound this read for safer reuse.
            df = read_frame(filename, f'SELECT * FROM "{table}" LIMIT 10000')
            st.caption(f"Quality summary over {len(df):,} rows (up to 10,000). Missing values do not include invalid sentinel values such as zero.")
            q = pd.DataFrame({"Column":df.columns, "Missing":df.isna().sum().values, "Distinct":df.nunique(dropna=False).values})
            st.dataframe(q, use_container_width=True, hide_index=True)
            st.metric("Repeated rows in inspected records", int(df.duplicated().sum()))
            targets = {"target", "diagnosis", "outcome", "class"}
            target = next((name for name in df.columns if name.lower() in targets), None)
            if target:
                st.subheader("Classification distribution")
                counts = df[target].value_counts(dropna=False).rename_axis("Label").reset_index(name="Records")
                counts["Label"] = counts["Label"].astype(str)
                st.bar_chart(counts.set_index("Label")["Records"])
                st.caption("Recorded dataset labels, not clinical prevalence.")

else:
    st.title("System overview")
    st.caption("Inspect the components that power the medical research workspace.")
    a,b,c = st.columns(3)
    with a: metric_card("Local datasets", f"{available} / 3", "SQLite connectivity checked")
    with b: metric_card("Specialized tools", "4", "Expected project tool registry")
    with c: metric_card("Records", f"{total:,}", "Across available local databases")
    st.subheader("Database availability")
    st.dataframe(pd.DataFrame(metadata), use_container_width=True, hide_index=True)
    st.subheader("Agent architecture")
    st.markdown("""
**Streamlit interface** → **OpenAI Agents SDK / Groq** → **Specialized tools**

- Heart, Cancer, Diabetes → LangChain `AgentExecutor` → SQLite
- Medical web search → Tavily → retrieved source text and URLs

The router selects tools based on the question. The database executes SQL; the model summarizes results.
""")
    st.subheader("Integration configuration")
    st.write("Groq API key:", "Present" if os.getenv("GROQ_API_KEY") else "Missing")
    st.write("Tavily API key:", "Present" if os.getenv("TAVILY_API_KEY") else "Missing")
    st.caption("Key presence is not proof of validity, quota or live connectivity. No paid inference requests are made on this page.")
    st.warning("Dataset provenance, label meanings and medical source quality must be verified before final submission. Do not use the application for clinical decisions.")
