"""Medora AI — Streamlit frontend for the existing medical agent project."""
import asyncio
import os
import re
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

AVATAR = "🩺"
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
RESPONSE_STYLE_GUIDE = """
RESPONSE PRESENTATION:
- Write like a clear, warm, knowledgeable medical research assistant.
- Answer the user's question directly first. Avoid robotic openings such as
  "As an AI language model" or "Certainly".
- Use readable Markdown, not plain unformatted walls of text.
- Use a short descriptive heading when the answer has multiple parts.
- Use **bold** for important findings, values, dataset names, and key terms.
- Use bullet points for short lists and numbered steps for procedures.
- Use Markdown tables only when comparing multiple categories or datasets.
- Use fenced code blocks for SQL or code when relevant.
- Use 1-3 relevant emojis naturally where they improve scanning; do not add
  an emoji to every sentence or bullet.
- Keep paragraphs short, add whitespace, and avoid unnecessary repetition.
- For dataset answers, clearly show the result, dataset/table, calculation or
  method when known, and a brief interpretation or limitation.
- Distinguish records from unique people and sample statistics from population
  statistics.
- For general medical information, use cautious wording and include source
  links actually returned by the web-search tool.
- Never invent statistics, sources, citations, calculations, or medical claims.
- Never output citation markers such as 【0†L1-L12】. Cite sources only as
  normal Markdown links using URLs returned by the web-search tool.
- Do not over-format simple answers. Use a compact answer when that is clearer.
"""

SUGGESTIONS = [
    ("Heart disease", "What is the average cholesterol level in the heart disease dataset?"),
    ("Cancer", "What is the average BMI of records with a positive cancer diagnosis?"),
    ("Diabetes", "How many records in the diabetes dataset have a positive classification?"),
    ("General medicine", "What are the common symptoms of diabetes?"),
]

st.set_page_config(page_title="Medora AI", page_icon="🩺", layout="wide", initial_sidebar_state="expanded")

# Design tokens: ink #0E2A30 · paper #F6F7F5 · surface #FFFFFF · rule #E2E7E4 · teal #0B7A6B · amber #A96A12
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Newsreader:opsz,wght@6..72,400;6..72,500;6..72,600&family=Public+Sans:wght@400;500;600;700&display=swap');
:root{--ink:#0E2A30;--ink2:#4B6168;--mute:#7A8D93;--paper:#F6F7F5;--surf:#fff;--rule:#E2E7E4;--teal:#0B7A6B;--tealbg:#E8F3F0;--amber:#A96A12;--amberbg:#FBF3E4;
--serif:'Newsreader',Georgia,serif;--sans:'Public Sans',system-ui,-apple-system,'Segoe UI',sans-serif}
html,body,.stApp,[data-testid="stMarkdownContainer"],button,input,textarea{font-family:var(--sans)}
.stApp{background:var(--paper);color:var(--ink)}
[data-testid="stHeader"]{background:transparent}
[data-testid="stMainBlockContainer"]{max-width:880px;padding:3rem 1.5rem 6rem}
h1,h2,h3{font-family:var(--serif)!important;color:var(--ink);font-weight:500!important;letter-spacing:-.015em}
:focus-visible{outline:2px solid var(--teal)!important;outline-offset:2px}

/* Sidebar */
[data-testid="stSidebar"]{background:#0E2A30;border-right:0}
[data-testid="stSidebar"] *{color:#C9DADD}
[data-testid="stSidebar"] [data-testid="stSidebarContent"]{padding:1.4rem 1rem}
[data-testid="stSidebar"] hr{border-color:#244850;margin:1.1rem 0}
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p{font-size:.78rem;color:#8EADB3}
[data-testid="stSidebar"] [role="radiogroup"]{gap:2px}
[data-testid="stSidebar"] [role="radiogroup"] label{padding:.5rem .7rem;border-radius:8px;width:100%;transition:background .15s}
[data-testid="stSidebar"] [role="radiogroup"] label:hover{background:#17363D}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked){background:#1D434B}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p{color:#fff;font-weight:600}
[data-testid="stSidebar"] [role="radiogroup"] label>div:first-child{display:none}
[data-testid="stSidebar"] button[kind="primary"]{background:#fff;color:#0E2A30;border:0;border-radius:10px;font-weight:600;min-height:42px}
[data-testid="stSidebar"] button[kind="primary"] p{color:#0E2A30}
[data-testid="stSidebar"] button[kind="primary"]:hover{background:#E8F3F0}
[data-testid="stSidebar"] button:not([kind="primary"]){background:transparent;border:1px solid #2C535B;border-radius:10px}
.brand{display:flex;align-items:center;gap:11px;margin:0 0 1.5rem .2rem}
.brand-icon{width:34px;height:34px;border-radius:10px;background:#1D434B;display:grid;place-items:center}
.brand-name{font-family:var(--serif);font-size:1.6rem;color:#fff;letter-spacing:-.02em;line-height:1}
.side-h{font-size:.8rem;font-weight:600;color:#8EADB3;margin:1.3rem 0 .4rem .2rem}
.src{display:flex;align-items:center;gap:10px;font-size:.86rem;padding:4px .2rem}
.dot{width:7px;height:7px;border-radius:50%;background:#4CC9A8;flex-shrink:0}
.dot.off{background:#C98A4C}
.src span:last-child{margin-left:auto;font-size:.78rem;color:#8EADB3;font-variant-numeric:tabular-nums}

/* Hero */
.hero{padding:1.2rem 0 2rem}
.hero h1{font-size:clamp(2.3rem,5vw,3.5rem);line-height:1.06;margin:0 0 1rem;max-width:640px}
.hero p{font-size:1.06rem;line-height:1.65;color:var(--ink2);max-width:540px;margin:0}
.ecg{display:block;margin-top:2rem;width:100%;max-width:560px;height:34px}
.ecg path{stroke-dasharray:900;stroke-dashoffset:900;animation:trace 2.4s ease-out .2s forwards}
@keyframes trace{to{stroke-dashoffset:0}}

/* Data sources strip */
.strip{display:grid;grid-template-columns:repeat(3,1fr);border-top:1px solid var(--rule);border-bottom:1px solid var(--rule);margin:0 0 2.4rem}
.cell{padding:1.05rem 1.2rem 1.1rem 0}
.cell+.cell{padding-left:1.2rem;border-left:1px solid var(--rule)}
.cell-l{font-size:.84rem;color:var(--ink2);font-weight:500}
.cell-v{font-family:var(--serif);font-size:2.1rem;line-height:1.15;color:var(--ink);font-variant-numeric:tabular-nums;margin:.15rem 0}
.cell-n{font-size:.8rem;color:var(--mute);line-height:1.4}
.sec{font-family:var(--serif);font-size:1.45rem;color:var(--ink);margin:0 0 .15rem}
.sec-sub{font-size:.9rem;color:var(--mute);margin:0 0 .9rem}

/* Suggestions as a ruled list */
div[class*="st-key-suggest_"] button{background:transparent;border:0;border-bottom:1px solid var(--rule);border-radius:0;min-height:0;padding:.95rem .2rem;justify-content:flex-start;text-align:left;width:100%;transition:background .15s,padding .15s}
div[class*="st-key-suggest_"] button div{text-align:left;justify-content:flex-start}
div[class*="st-key-suggest_"] button p{color:var(--ink);font-size:1rem;line-height:1.5;margin:0}
div[class*="st-key-suggest_"] button p strong{display:block;color:var(--teal);font-size:.82rem;font-weight:600;margin-bottom:.15rem}
div[class*="st-key-suggest_"] button:hover{background:var(--surf);padding-left:.8rem;border-bottom-color:var(--rule)}
div[class*="st-key-suggest_"]{margin:0}
[data-testid="stMain"] [data-testid="stHorizontalBlock"]:has(div[class*="st-key-suggest_"]){gap:2rem}

/* Conversation */
[data-testid="stChatMessage"]{background:transparent;border:0;padding:.6rem 0;margin:0;gap:.9rem}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]){background:var(--tealbg);border-radius:14px;padding:.9rem 1.1rem;margin:1.2rem 0 .4rem}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) p{color:var(--ink);font-weight:500}
div[class*="st-key-medora_assistant_answer_"]{background:var(--surf);border:1px solid var(--rule);border-radius:14px;padding:1.2rem 1.5rem 1rem;margin:.2rem 0 .5rem}
div[class*="st-key-medora_assistant_answer_"] .ans-head{display:flex;align-items:center;gap:8px;font-size:.82rem;font-weight:600;color:var(--teal);margin-bottom:.7rem}
div[class*="st-key-medora_assistant_answer_"] .ans-head.err{color:var(--amber)}
div[class*="st-key-medora_assistant_answer_"] .ans-head i{width:6px;height:6px;border-radius:50%;background:currentColor}
div[class*="st-key-medora_assistant_answer_"] [data-testid="stMarkdownContainer"]{color:#27434A;font-size:1rem;line-height:1.75;overflow-wrap:anywhere}
div[class*="st-key-medora_assistant_answer_"] [data-testid="stMarkdownContainer"] :is(h1,h2,h3,h4){font-family:var(--serif);color:var(--ink);font-weight:500;line-height:1.25;margin:1.2rem 0 .5rem}
div[class*="st-key-medora_assistant_answer_"] [data-testid="stMarkdownContainer"] h1{font-size:1.6rem}
div[class*="st-key-medora_assistant_answer_"] [data-testid="stMarkdownContainer"] h2{font-size:1.38rem}
div[class*="st-key-medora_assistant_answer_"] [data-testid="stMarkdownContainer"] h3{font-size:1.18rem}
div[class*="st-key-medora_assistant_answer_"] [data-testid="stMarkdownContainer"] strong{color:var(--ink);font-weight:650}
div[class*="st-key-medora_assistant_answer_"] [data-testid="stMarkdownContainer"] li{margin:.25rem 0;line-height:1.65}
div[class*="st-key-medora_assistant_answer_"] [data-testid="stMarkdownContainer"] a{color:var(--teal);text-underline-offset:3px}
div[class*="st-key-medora_assistant_answer_"] [data-testid="stMarkdownContainer"] blockquote{border-left:3px solid var(--teal);background:var(--tealbg);border-radius:0 8px 8px 0;padding:.6rem .9rem;margin:.8rem 0}
div[class*="st-key-medora_assistant_answer_"] [data-testid="stMarkdownContainer"] :not(pre)>code{background:var(--tealbg);color:var(--teal);border-radius:4px;padding:.1rem .35rem;font-size:.88em}
div[class*="st-key-medora_assistant_answer_"] [data-testid="stMarkdownContainer"] pre{border-radius:10px;margin:.7rem 0 1rem}
div[class*="st-key-medora_assistant_answer_"] [data-testid="stMarkdownContainer"] table{border-collapse:collapse;font-size:.9rem;display:block;overflow-x:auto}
div[class*="st-key-medora_assistant_answer_"] [data-testid="stMarkdownContainer"] th{background:var(--paper);color:var(--ink);font-weight:600;text-align:left;border-bottom:1px solid var(--ink)}
div[class*="st-key-medora_assistant_answer_"] [data-testid="stMarkdownContainer"] :is(td,th){padding:.5rem .8rem;border-bottom:1px solid var(--rule)}
[data-testid="stCaptionContainer"]{color:var(--mute)}
[data-testid="stExpander"]{border:1px solid var(--rule);border-radius:12px;background:var(--surf)}
[data-testid="stStatusWidget"],[data-testid="stStatus"]{border:1px solid var(--rule);border-radius:12px;background:var(--surf)}

/* Input */
[data-testid="stBottom"]>div,[data-testid="stBottomBlockContainer"]{background:linear-gradient(transparent,var(--paper) 35%)}
[data-testid="stChatInput"]{border-radius:14px;border:1px solid #C9D4D1;background:var(--surf);box-shadow:0 2px 10px rgba(14,42,48,.06)}
[data-testid="stChatInput"]:focus-within{border-color:var(--teal);box-shadow:0 0 0 3px rgba(11,122,107,.14)}
[data-testid="stChatInput"] textarea{font-size:1rem}

/* Generic */
.stButton>button,.stDownloadButton>button{border-radius:10px;min-height:42px;font-weight:500}
[data-testid="stMain"] .stDownloadButton>button{border:1px solid #C9D4D1;background:var(--surf);color:var(--ink)}
[data-testid="stMain"] .stDownloadButton>button:hover,[data-testid="stMain"] .stButton>button:not([kind="primary"]):hover{border-color:var(--teal);color:var(--teal)}
[data-testid="stTabs"] [role="tab"]{font-weight:500}
[data-testid="stTabs"] [aria-selected="true"]{color:var(--teal)}
[data-testid="stDataFrame"]{border:1px solid var(--rule);border-radius:10px;overflow:hidden}
.page-title{font-family:var(--serif);font-size:2.3rem;font-weight:500;letter-spacing:-.02em;margin:0 0 .3rem;line-height:1.1}
.page-sub{color:var(--ink2);margin:0 0 1.6rem}
.footer-note{font-size:.78rem;color:var(--mute);line-height:1.55;margin:1.6rem 0 .5rem;max-width:620px}
@media(max-width:720px){.strip{grid-template-columns:1fr}.cell+.cell{padding-left:0;border-left:0;border-top:1px solid var(--rule)}.hero h1{font-size:2.2rem}}
@media(prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}.ecg path{stroke-dashoffset:0}}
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


def clean_answer(text):
    """Remove gpt-oss citation markers like 【0†L1-L12】 (and spacing before them)."""
    return re.sub(r"\s*【[^】]*】", "", text).strip()


def reset_chat():
    st.session_state.messages = []
    st.session_state.pending_question = None
    st.session_state.page = "Research assistant"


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
        existing_instructions = agent.instructions or ""
        agent.instructions = existing_instructions + "\n\n" + RESPONSE_STYLE_GUIDE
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
        return clean_answer(str(result.final_output)), calls


def stat_strip(cells):
    """One ruled row of figures. Values are static labels or locally computed numbers."""
    html = "".join(f'<div class="cell"><div class="cell-l">{l}</div><div class="cell-v">{v}</div><div class="cell-n">{n}</div></div>' for l, v, n in cells)
    st.markdown(f'<div class="strip">{html}</div>', unsafe_allow_html=True)


def page_header(title, sub):
    st.markdown(f'<h1 class="page-title">{title}</h1><p class="page-sub">{sub}</p>', unsafe_allow_html=True)


def render_assistant_answer(content, key, is_error=False):
    """Render an assistant response as styled, readable Markdown."""
    label = "Needs attention" if is_error else "Medora"
    with st.container(key=key):
        st.markdown(f'<div class="ans-head {"err" if is_error else ""}"><i></i>{label}</div>', unsafe_allow_html=True)
        st.markdown(content, unsafe_allow_html=False)  # model text is Markdown, never raw HTML


def show_activity(message):
    calls = message.get("calls", [])
    elapsed = message.get("elapsed")
    if elapsed is not None:
        st.caption(f"{len(calls)} tool call(s) · {elapsed:.1f}s · Groq")
    if calls:
        with st.expander("Tool activity and evidence"):
            for i, call in enumerate(calls, 1):
                st.markdown(f"**{i}. {TOOLS.get(call['name'], call['name'])}**")
                if call["output"] is not None:
                    st.code(call["output"], language="text")
                else:
                    st.caption("No matching tool output was captured.")
    elif elapsed is not None:
        st.warning("No tool was used for this answer. Verify factual claims before relying on it.")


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
    st.session_state.page = "Research assistant"
if "pending_question" not in st.session_state:
    st.session_state.pending_question = None

metadata = dataset_metadata()
available = sum(row["Status"] == "Available" for row in metadata)
total = sum(row["Records"] or 0 for row in metadata)

with st.sidebar:
    st.markdown('<div class="brand"><div class="brand-icon"><svg width="20" height="20" viewBox="0 0 26 26"><path d="M2 13h6l4-9 5 17 3-8h4" stroke="#4CC9A8" stroke-width="2.4" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg></div><div class="brand-name">Medora</div></div>', unsafe_allow_html=True)
    st.button("New conversation", type="primary", use_container_width=True, on_click=reset_chat)
    st.markdown('<div class="side-h">Workspace</div>', unsafe_allow_html=True)
    st.radio("Workspace", ["Research assistant", "Dataset explorer", "System overview"], key="page", label_visibility="collapsed")
    st.markdown('<div class="side-h">Data sources</div>', unsafe_allow_html=True)
    for row in metadata:
        ok = row["Status"] == "Available"
        count = f'{row["Records"]:,}' if ok else "offline"
        st.markdown(f'<div class="src"><span class="dot {"" if ok else "off"}"></span><span>{row["Dataset"]}</span><span>{count}</span></div>', unsafe_allow_html=True)
    st.markdown('<div class="src"><span class="dot"></span><span>Medical web search</span></div>', unsafe_allow_html=True)
    st.divider()
    st.caption(f"Model · {os.getenv('GROQ_MODEL', 'openai/gpt-oss-120b')}")
    st.caption("Groq key " + ("set" if os.getenv("GROQ_API_KEY") else "missing") + " · Tavily key " + ("set" if os.getenv("TAVILY_API_KEY") else "missing"))
    if st.session_state.messages:
        st.download_button("Export conversation", transcript(), "medora-conversation.md", "text/markdown", use_container_width=True)
    st.caption("For research and education. Not for clinical diagnosis.")

page = st.session_state.page

if page == "Research assistant":
    if not st.session_state.messages:
        st.markdown('''<div class="hero"><h1>Ask your medical data a question.</h1><p>Query the heart disease, cancer and diabetes datasets in plain language, or look up general medical information with sources you can check.</p><svg class="ecg" viewBox="0 0 560 34" preserveAspectRatio="none"><path d="M0 18h170l10-4 8 4h40l8 0 8-14 10 28 9-14h24l10-5 9 5h248" fill="none" stroke="#0B7A6B" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" vector-effect="non-scaling-stroke"/></svg></div>''', unsafe_allow_html=True)
        stat_strip([(r["Dataset"], f'{r["Records"]:,}' if r["Records"] is not None else "—", DATASETS[r["Dataset"]][2] if r["Records"] is not None else "Database unavailable") for r in metadata])
        st.markdown('<div class="sec">Try a question</div><div class="sec-sub">Select one to run it, or type your own below.</div>', unsafe_allow_html=True)
        for start in range(0, len(SUGGESTIONS), 2):
            cols = st.columns(2)
            for col, (title, question) in zip(cols, SUGGESTIONS[start:start + 2]):
                with col:
                    st.button(f"**{title}**  \n{question}", key=f"suggest_{title}", use_container_width=True, on_click=set_question, args=(question,))

    if available < 3:
        st.info("Some databases are unavailable. Run create_databases.py, then check the Dataset explorer. Web search may still work.")

    for message_index, message in enumerate(st.session_state.messages):
        with st.chat_message(message["role"], avatar=AVATAR if message["role"] == "assistant" else None):
            if message["role"] == "assistant":
                render_assistant_answer(message["content"], key=f"medora_assistant_answer_{message_index}", is_error=message.get("error", False))
                show_activity(message)
            else:
                st.markdown(message["content"])

    st.markdown('<div class="footer-note">For research and education only. Do not enter identifiable patient data. Dataset statistics are not population estimates, and this tool does not give clinical advice.</div>', unsafe_allow_html=True)
    typed = st.chat_input("Ask about a dataset or a medical topic", max_chars=2000)
    prompt = typed or st.session_state.pending_question
    st.session_state.pending_question = None
    if prompt and prompt.strip():
        prompt = prompt.strip()
        if not os.getenv("GROQ_API_KEY"):
            st.error("GROQ_API_KEY is missing. Add it to your .env file and restart the app.")
        else:
            st.session_state.messages.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)
            with st.chat_message("assistant", avatar=AVATAR):
                started = time.perf_counter()
                with st.status("Researching your question…", expanded=True) as status:
                    st.write("Connecting to the medical agent and its tools.")
                    try:
                        # Keep a bounded text history to reduce free-tier token usage.
                        prior = [m for m in st.session_state.messages[:-1] if not m.get("error")]
                        history = [{"role": m["role"], "content": m["content"][:4000]} for m in prior[-4:]]
                        history.append({"role": "user", "content": prompt})
                        answer, calls = asyncio.run(run_medical_agent(history))
                        status.update(label="Research complete", state="complete", expanded=False)
                        msg = {"role": "assistant", "content": answer, "calls": calls, "elapsed": time.perf_counter() - started}
                    except Exception as exc:
                        status.update(label="Research could not be completed", state="error", expanded=False)
                        msg = {"role": "assistant", "content": f"The agent could not complete this request ({type(exc).__name__}). Check your API keys, Groq usage limits, database files and the terminal logs, then try again.", "error": True}
                st.session_state.messages.append(msg)
            st.rerun()

elif page == "Dataset explorer":
    page_header("Dataset explorer", "Browse the local databases directly. No AI model is called and no API credits are used.")
    left, right = st.columns([4, 1], vertical_alignment="bottom")
    with left:
        label = st.selectbox("Dataset", list(DATASETS))
    with right:
        if st.button("Refresh", use_container_width=True):
            dataset_metadata.clear()
            st.rerun()
    filename, table, description = DATASETS[label]
    item = next(m for m in metadata if m["Dataset"] == label)
    if item["Status"] != "Available":
        st.warning(f"{filename} or its expected table is unavailable. Run python create_databases.py from the project root.")
    else:
        stat_strip([("Records", f"{item['Records']:,}", "Stored rows, not unique patients"), ("Columns", str(item["Columns"]), description), ("Access", "Read-only", "SQLite query-only connection")])
        tab1, tab2, tab3 = st.tabs(["Records", "Schema", "Data quality"])
        with tab1:
            limit = st.select_slider("Preview rows", options=[10, 25, 50, 100, 250], value=25)
            preview = read_frame(filename, f'SELECT * FROM "{table}" LIMIT ?', (limit,))
            shown = preview.copy()
            shown.index = pd.RangeIndex(1, len(shown) + 1, name="#")  # 1-based row numbers
            st.dataframe(shown, use_container_width=True, hide_index=False)
            st.download_button("Download preview as CSV", preview.to_csv(index=False), f"{table}-preview.csv", "text/csv")
        with tab2:
            schema = read_frame(filename, f'PRAGMA table_info("{table}")')
            schema_view = schema[["name", "type", "notnull", "pk"]].rename(columns={"name": "Column", "type": "SQLite type", "notnull": "Required", "pk": "Primary key"})
            schema_view.index = pd.RangeIndex(1, len(schema_view) + 1, name="#")
            st.dataframe(schema_view, use_container_width=True, hide_index=False)
        with tab3:
            df = read_frame(filename, f'SELECT * FROM "{table}" LIMIT 10000')
            st.caption(f"Summary of {len(df):,} rows (up to 10,000). Missing values do not include placeholder values such as zero.")
            q = pd.DataFrame({"Column": df.columns, "Missing": df.isna().sum().values, "Distinct": df.nunique(dropna=False).values})
            q.index = pd.RangeIndex(1, len(q) + 1, name="#")
            st.dataframe(q, use_container_width=True, hide_index=False)
            st.metric("Repeated rows", int(df.duplicated().sum()))
            targets = {"target", "diagnosis", "outcome", "class"}
            target = next((name for name in df.columns if name.lower() in targets), None)
            if target:
                st.subheader("Label distribution")
                counts = df[target].value_counts(dropna=False).rename_axis("Label").reset_index(name="Records")
                counts["Label"] = counts["Label"].astype(str)
                st.bar_chart(counts.set_index("Label")["Records"], color="#0B7A6B")
                st.caption("Recorded dataset labels, not clinical prevalence.")

else:
    page_header("System overview", "What powers the workspace, and whether each part is ready.")
    stat_strip([("Local datasets", f"{available} of 3", "SQLite connectivity checked"), ("Tools", "4", "Three SQL tools and web search"), ("Records", f"{total:,}", "Across available databases")])
    st.subheader("Database availability")
    st.dataframe(pd.DataFrame(metadata), use_container_width=True, hide_index=True)
    st.subheader("How it works")
    st.markdown("""
**Streamlit interface** → **OpenAI Agents SDK with Groq** → **Specialized tools**

- Heart disease, cancer and diabetes: LangChain `AgentExecutor` → SQLite
- Medical web search: Tavily → retrieved source text and URLs

The agent chooses a tool based on the question. The database runs the SQL, and the model summarizes the result.
""")
    st.subheader("Integrations")
    st.write("Groq API key:", "Present" if os.getenv("GROQ_API_KEY") else "Missing")
    st.write("Tavily API key:", "Present" if os.getenv("TAVILY_API_KEY") else "Missing")
    st.caption("A key being present does not confirm it is valid or has quota. This page makes no paid requests.")
    st.warning("Check dataset provenance, label meanings and source quality before final submission. Do not use this app for clinical decisions.")