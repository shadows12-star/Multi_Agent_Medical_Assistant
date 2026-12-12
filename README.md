# Medora AI — Medical Multi-Tool Research Assistant

Medora AI is an educational medical-data research application that
combines a Streamlit interface, a Groq-powered AI agent, SQL agents for
local medical datasets, and web search for general medical knowledge.

Users can ask questions about records in the Heart Disease, Cancer, and
Diabetes datasets, explore the underlying SQLite tables, and ask general
medical-information questions. The main agent selects the relevant tool
and returns a natural-language response.

> **Important:** Medora AI is an educational and research project. It is
> not a medical device, does not provide diagnoses, and must not be used
> to make treatment decisions. Dataset statistics describe the supplied
> datasets only; they are not estimates of disease prevalence in the
> general population.

------------------------------------------------------------------------

## Contents

- [Project highlights](#project-highlights)
- [Application screenshots](#application-screenshots)
- [Architecture](#architecture)
- [Technology stack](#technology-stack)
- [Project structure](#project-structure)
- [Datasets and provenance](#datasets-and-provenance)
- [Requirements](#requirements)
- [Setup on Windows](#setup-on-windows)
- [Environment variables](#environment-variables)
- [Prepare the datasets and
  databases](#prepare-the-datasets-and-databases)
- [Run the application](#run-the-application)
- [How to use Medora AI](#how-to-use-medora-ai)
- [How tool routing works](#how-tool-routing-works)
- [Security and privacy](#security-and-privacy)
- [Known limitations](#known-limitations)
- [Troubleshooting](#troubleshooting)
- [Development roadmap](#development-roadmap)

------------------------------------------------------------------------

## Project highlights

### AI Research Assistant

- Chat interface built with Streamlit.
- Main agent orchestrated with the OpenAI Agents SDK.
- Groq used as the model provider through an OpenAI-compatible API.
- Tool selection based on the user’s question and the agent’s
  instructions.
- Session-based follow-up context.
- Suggested questions for each dataset and general medical knowledge.
- Tool activity and captured tool output can be inspected after a
  response.
- Conversation can be exported as a Markdown file.

### Medical dataset tools

Three specialized tools answer questions from local SQLite databases:

| Tool                 | Database           | Table           |
|:---------------------|:-------------------|:----------------|
| `HeartDiseaseDBTool` | `heart_disease.db` | `heart_disease` |
| `CancerDBTool`       | `cancer.db`        | `cancer`        |
| `DiabetesDBTool`     | `diabetes.db`      | `diabetes`      |

The database tools use a reusable LangChain SQL-agent implementation.
The language model generates SQL; SQLite executes the query and returns
the data used to formulate the answer.

### General medical web search

`MedicalWebSearchTool` uses Tavily to retrieve general medical
information. The configured search is restricted to selected
health-information domains, including:

- `who.int`
- `cdc.gov`
- `nih.gov`
- `nhs.uk`
- `cancer.gov`

Search availability, results, and API quotas depend on the Tavily
account and service.

### Dataset Explorer

The Dataset Explorer reads the local SQLite databases without calling
the language model. It provides:

- Dataset availability, record counts, and column counts.
- A preview of selected records.
- SQLite column names and types.
- A bounded data-quality summary.
- Missing-value and distinct-value counts.
- Duplicate-row count for the inspected records.
- A classification distribution when a recognized target column is
  present.
- CSV download of the displayed record preview.

### System Overview

The System Overview page displays database availability, record totals,
expected tool integrations, and whether the required API keys are
present. Key presence does not prove that a key is valid or that an
external service is reachable.

------------------------------------------------------------------------

## Application screenshots

Screenshots should show the **actual application running locally**, not
design mockups.

The following captures are recommended for the repository:

| Suggested file                                   | What to capture                                            |
|:-------------------------------------------------|:-----------------------------------------------------------|
| `docs/screenshots/01-research-assistant.png`     | Medora AI landing page and suggested questions             |
| `docs/screenshots/02-chat-and-tool-activity.png` | A completed question with the tool activity panel expanded |
| `docs/screenshots/03-dataset-explorer.png`       | Dataset Explorer showing records and schema                |
| `docs/screenshots/04-system-overview.png`        | System Overview and database availability                  |

No screenshots are embedded in this initial README because verified
captures from a running local application were not supplied when this
file was prepared. Add genuine screenshots to `docs/screenshots/` and
link them here when available. This keeps the README free of broken
image links and avoids presenting mockups as real application captures.

------------------------------------------------------------------------

## Architecture

``` text
                         ┌────────────────────────┐
                         │        User            │
                         └───────────┬────────────┘
                                     │
                                     ▼
                         ┌────────────────────────┐
                         │     Streamlit UI       │
                         │  Chat / Explorer /     │
                         │     System Overview    │
                         └───────────┬────────────┘
                                     │
                                     ▼
                         ┌────────────────────────┐
                         │    Main AI Agent       │
                         │ OpenAI Agents SDK      │
                         │       + Groq           │
                         └───────────┬────────────┘
                                     │
                  ┌──────────────────┼──────────────────┐
                  │                  │                  │
                  ▼                  ▼                  ▼
       ┌──────────────────┐ ┌──────────────────┐ ┌──────────────────┐
       │ HeartDisease     │ │ CancerDBTool     │ │ DiabetesDBTool   │
       │ DBTool           │ │                  │ │                  │
       └────────┬─────────┘ └────────┬─────────┘ └────────┬─────────┘
                │                   │                    │
                └───────────────────┼────────────────────┘
                                    ▼
                         ┌────────────────────────┐
                         │ Reusable SQL Agent     │
                         │ LangChain SQL Agent    │
                         │ + SQLAlchemy           │
                         └───────────┬────────────┘
                                     │
                 ┌───────────────────┼───────────────────┐
                 ▼                   ▼                   ▼
          heart_disease.db       cancer.db           diabetes.db

                         ┌────────────────────────┐
                         │ MedicalWebSearchTool   │
                         │       Tavily           │
                         └───────────┬────────────┘
                                     │
                                     ▼
                              Medical websites
```

### Request flow

1.  The user submits a question in the Streamlit chat.
2.  The main agent receives the question and chooses an appropriate
    tool.
3.  A dataset question is passed to the matching database tool.
4.  The database tool invokes the reusable LangChain SQL agent.
5.  The SQL agent inspects the available schema, generates a query, and
    requests execution.
6.  SQLite executes the query against the selected local database.
7.  The result is returned to the main agent, which prepares a
    natural-language response.
8.  General medical-information questions are routed to the Tavily
    search tool instead.
9.  The Streamlit interface displays the response and any captured tool
    activity.

For questions requiring multiple datasets or both dataset and web
information, the main agent may invoke more than one tool. Actual
routing depends on the model, tool descriptions, and agent instructions.

------------------------------------------------------------------------

## Technology stack

| Layer               | Technology                     | Purpose                                 |
|:--------------------|:-------------------------------|:----------------------------------------|
| Frontend            | Streamlit                      | Web interface                           |
| Styling             | Custom CSS and Streamlit theme | Visual design                           |
| Main orchestration  | OpenAI Agents SDK              | Main agent and function tools           |
| Model provider      | Groq API                       | Language-model inference                |
| SQL agent           | LangChain                      | Natural-language-to-SQL workflow        |
| SQL integration     | LangChain Community            | SQL database tools and utilities        |
| Database connection | SQLAlchemy                     | Database engine and connections         |
| Storage             | SQLite                         | Local medical dataset databases         |
| Data preparation    | Pandas                         | CSV loading, inspection, and conversion |
| Web search          | Tavily                         | General medical web search              |
| Configuration       | python-dotenv                  | Environment-variable loading            |
| Exploration         | Jupyter Notebook               | Dataset exploration and preparation     |

------------------------------------------------------------------------

## Project structure

The project is expected to follow this structure:

``` text
medora-ai/
│
├── app.py
├── main_agent.py
├── sql_agent.py
├── create_databases.py
├── config.py
├── test_sql_agent.py
├── data_preparation.ipynb
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
│
├── .streamlit/
│   └── config.toml
│
├── data/
│   ├── heart.csv
│   ├── cancer.csv
│   └── diabetes.csv
│
├── databases/
│   ├── heart_disease.db
│   ├── cancer.db
│   └── diabetes.db
│
└── tools/
    ├── __init__.py
    ├── heart_tool.py
    ├── cancer_tool.py
    ├── diabetes_tool.py
    └── web_search_tool.py
```

**Note:** The `data/`, `databases/`, and `venv/` directories are
intended to be excluded from Git. They are generated or locally
maintained and should be created/populated during setup. The exact files
in your working repository may include additional notebooks or
development files.

------------------------------------------------------------------------

## Datasets and provenance

The application uses three public datasets. The CSV files and generated
SQLite databases are local inputs; they are not included in this
repository by default.

| Dataset           | Source                                                                                                         | Expected local CSV  |
|:------------------|:---------------------------------------------------------------------------------------------------------------|:--------------------|
| Heart Disease     | [Kaggle — Heart Disease Dataset](https://www.kaggle.com/datasets/johnsmith88/heart-disease-dataset)            | `data/heart.csv`    |
| Cancer Prediction | [Kaggle — Cancer Prediction Dataset](https://www.kaggle.com/datasets/rabieelkharoua/cancer-prediction-dataset) | `data/cancer.csv`   |
| Diabetes          | [Plotly GitHub — diabetes.csv](https://github.com/plotly/datasets/blob/master/diabetes.csv)                    | `data/diabetes.csv` |

### Diabetes dataset substitution

The original assignment listed a Kaggle diabetes dataset. During setup,
access to the Kaggle resource returned an HTTP 403 response. A publicly
accessible Plotly GitHub copy of the Pima Indians Diabetes dataset was
used as a replacement.

The replacement is expected to contain 768 records and 9 columns,
including the `Outcome` target column. It is **not claimed to be
identical to the originally specified Kaggle resource**. This
substitution should be disclosed in the assignment and approved by the
instructor where required.

The Pima dataset contains zero values in some measurement columns that
may represent unavailable measurements rather than valid physiological
measurements. For example, inspect zero values in `Glucose`,
`BloodPressure`, `SkinThickness`, `Insulin`, and `BMI` before
interpreting averages. The project should preserve the original data and
clearly state any exclusion rule used in a particular analysis.

### Expected table and target names

| Dataset       | SQLite table    | Common target column |
|:--------------|:----------------|:---------------------|
| Heart Disease | `heart_disease` | `target`             |
| Cancer        | `cancer`        | `Diagnosis`          |
| Diabetes      | `diabetes`      | `Outcome`            |

The actual CSV headers are authoritative. If a downloaded file uses
different column names, update the database-tool descriptions and SQL
instructions to match the file rather than assuming these names.

### Data-use responsibility

Check the dataset provider’s current license, terms, attribution
requirements, and any consent or provenance concerns before
redistributing dataset files. Do not assume that a publicly accessible
download is automatically approved for redistribution or clinical use.

------------------------------------------------------------------------

## Requirements

- Windows 10/11 or another operating system capable of running Python.
- Python 3.10 or later recommended.
- VS Code or another Python development environment.
- A Groq API key.
- A Tavily API key for the web-search tool.
- The three CSV files saved in the expected `data/` directory.
- Internet access for Groq and Tavily requests.

The project uses the following Python packages. Keep `requirements.txt`
in sync with the imports and versions used by the project:

``` text
streamlit
pandas
sqlalchemy
python-dotenv
openai
openai-agents
langchain
langchain-community
langchain-groq
tavily-python
```

For notebook-based data preparation, also install:

``` text
jupyter
ipykernel
kagglehub
```

Install the packages through the project’s virtual environment. Package
versions and provider model availability can change; use compatible
versions and record tested versions in `requirements.txt`.

------------------------------------------------------------------------

## Setup on Windows

Run the following commands from the project root.

### 1. Create and activate a virtual environment

**PowerShell:**

``` powershell
py -3.12 -m venv venv
.\venv\Scripts\Activate.ps1
```

If PowerShell blocks activation for the current terminal session:

``` powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
```

**Git Bash:**

``` bash
python -m venv venv
source venv/Scripts/activate
```

### 2. Upgrade pip and install dependencies

``` bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If the notebook dependencies are not in `requirements.txt`:

``` bash
python -m pip install jupyter ipykernel kagglehub
```

### 3. Create local directories

``` bash
mkdir data
mkdir databases
```

If the directories already exist, keep their contents.

### 4. Add the dataset CSV files

Place the files in the `data/` directory with these exact names:

``` text
data/heart.csv
data/cancer.csv
data/diabetes.csv
```

The application expects the database files to be generated from these
CSV files. Do not rename the files unless you also update
`create_databases.py`.

------------------------------------------------------------------------

## Environment variables

Create a local `.env` file in the project root. Do not commit this file.

Example:

``` env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b
TAVILY_API_KEY=your_tavily_api_key
```

- `GROQ_API_KEY`: API key used for model inference.
- `GROQ_MODEL`: Groq model identifier configured for the project. Use a
  model currently available to your Groq account and compatible with the
  required tool-calling workflow.
- `TAVILY_API_KEY`: API key used by `MedicalWebSearchTool`.

The project configuration should load these values with `python-dotenv`.
The backend configuration is expected to expose the variables and model
objects used by `main_agent.py` and `sql_agent.py`.

A safe `.env.example` can be committed with placeholder values:

``` env
GROQ_API_KEY=
GROQ_MODEL=openai/gpt-oss-120b
TAVILY_API_KEY=
```

Never put real API keys in Python files, notebooks, screenshots, logs,
or Git commits.

Groq and Tavily free-tier access, quotas, model availability, and rate
limits are controlled by their providers and may change.

------------------------------------------------------------------------

## Prepare the datasets and databases

### 1. Explore the CSV files

Open `data_preparation.ipynb` in VS Code or Jupyter. Load the local CSVs
with Pandas and inspect:

- Row and column counts.
- Column names and data types.
- Missing values.
- Duplicate rows.
- Target-label distribution.
- Invalid or sentinel values, including zero-coded measurements in the
  Pima diabetes data.

Do not silently remove or modify records. Keep raw data unchanged and
document any analysis-specific cleaning rule.

### 2. Generate the SQLite databases

Run this command from the project root:

``` bash
python create_databases.py
```

The script is expected to create:

``` text
databases/heart_disease.db
databases/cancer.db
databases/diabetes.db
```

with the corresponding tables:

``` text
heart_disease
cancer
diabetes
```

If database creation fails, verify that all three CSV files exist and
that the expected column headers are present.

### 3. Test the SQL agent

If `test_sql_agent.py` is present in your working copy, run:

``` bash
python test_sql_agent.py
```

This tests the reusable LangChain SQL-agent path independently of the
Streamlit interface.

------------------------------------------------------------------------

## Run the application

From the project root, with the virtual environment activated:

``` bash
python -m streamlit run app.py
```

Streamlit prints a local URL, normally:

``` text
http://localhost:8501
```

Open that address in your browser.

To stop the server, return to the terminal and press `Ctrl + C`.

------------------------------------------------------------------------

## How to use Medora AI

### AI Research Assistant

Ask questions about the local datasets, for example:

``` text
How many records are in the heart disease dataset?
What is the average cholesterol level in the heart dataset?
How many cancer records have a positive diagnosis label?
What is the average glucose level in the diabetes dataset?
Compare the average age across the three datasets.
```

For general medical knowledge, try:

``` text
What is diabetes?
What are common symptoms of heart disease?
What are common cancer risk factors?
What are general approaches to diabetes prevention?
```

The main agent is instructed to use the database tools for
dataset-specific questions and the web-search tool for general medical
information. Check the displayed tool activity and source URLs when
reviewing an answer.

### Dataset Explorer

1.  Open **Dataset Explorer** in the sidebar.
2.  Select Heart Disease, Cancer, or Diabetes.
3.  Inspect record previews and the SQLite schema.
4.  Open **Data quality** to review the bounded quality summary.
5.  Download the displayed preview as CSV if needed.

The explorer uses local read-only SQLite connections and does not need
to call Groq for these operations.

### System Overview

Open **System Overview** to inspect database availability, record
totals, expected integrations, and whether the Groq and Tavily
environment variables are present.

------------------------------------------------------------------------

## How tool routing works

The main agent receives four registered tools:

| Tool                   | Use it for                                                                           |
|:-----------------------|:-------------------------------------------------------------------------------------|
| `HeartDiseaseDBTool`   | Statistics and records in the heart disease database                                 |
| `CancerDBTool`         | Statistics and records in the cancer database                                        |
| `DiabetesDBTool`       | Statistics and records in the diabetes database                                      |
| `MedicalWebSearchTool` | General medical definitions, symptoms, causes, prevention, and treatment information |

Examples:

| User question                                                    | Expected tool                                 |
|:-----------------------------------------------------------------|:----------------------------------------------|
| “How many rows are in the heart dataset?”                        | `HeartDiseaseDBTool`                          |
| “What is the average BMI in cancer-positive records?”            | `CancerDBTool`                                |
| “How many diabetes records have Outcome = 1?”                    | `DiabetesDBTool`                              |
| “What are common symptoms of diabetes?”                          | `MedicalWebSearchTool`                        |
| “Compare average age across the three datasets.”                 | All relevant database tools                   |
| “Count positive diabetes records and explain diabetes symptoms.” | Diabetes database tool and medical web search |

Routing is performed by the language model using the tool descriptions
and agent instructions. These are expected routes, not a guarantee that
every model response will select the correct tool. Test routing and
verify important answers.

------------------------------------------------------------------------

## Security and privacy

- Keep `.env`, API keys, credentials, and provider tokens out of version
  control.
- Keep `venv/`, local CSV files, and generated SQLite databases out of
  Git unless there is a deliberate and permitted reason to include them.
- The SQL-agent connection is designed for read-only database access.
  The frontend’s Dataset Explorer also opens SQLite in
  read-only/query-only mode.
- Read-only database access reduces the risk of accidental changes; it
  does not make untrusted SQL or model-generated output inherently safe.
- Do not enter names, addresses, medical record numbers, contact
  details, or other identifiable patient information.
- Questions sent to Groq or Tavily are processed by those external
  services under their respective terms and privacy policies.
- Do not use the application for emergency advice, diagnosis, medication
  selection, or treatment decisions.
- Review external search sources and verify important medical
  information with qualified professionals and authoritative guidance.

------------------------------------------------------------------------

## Known limitations

1.  **Educational dataset scope:** These datasets are small, curated
    public datasets and may not represent current clinical populations.
2.  **Dataset substitution:** The diabetes CSV is a GitHub-hosted Pima
    dataset copy used as a replacement for the originally specified
    Kaggle dataset. It is not claimed to be identical to that resource.
3.  **Data quality:** Missing measurements may be encoded as zeros or
    other sentinel values. A simple `isnull()` check will not detect
    every invalid measurement.
4.  **Label interpretation:** Confirm each dataset’s documentation
    before interpreting target values such as `0` and `1`.
5.  **Generated SQL:** The LLM can generate an incorrect or incomplete
    query. Verify important results against direct SQL or Pandas
    calculations.
6.  **Population interpretation:** A dataset count or percentage must
    not be described as population prevalence unless the sampling design
    supports that conclusion.
7.  **Conversation state:** Chat history is held in Streamlit session
    state. The current frontend does not promise persistent chat history
    across browser sessions or application restarts.
8.  **Tool activity:** The interface displays captured tool calls after
    the agent run completes. It is not a live execution trace, and
    captured output may be truncated.
9.  **API dependency:** AI chat and web search require valid provider
    credentials, network access, available models, and remaining API
    quota.
10. **No clinical validation:** The application has not been validated
    for clinical use.

------------------------------------------------------------------------

## Troubleshooting

| Problem                          | What to check                                                                                                           |
|:---------------------------------|:------------------------------------------------------------------------------------------------------------------------|
| `GROQ_API_KEY is missing`        | Confirm `.env` exists in the project root and contains the key. Restart Streamlit after changing environment variables. |
| `TAVILY_API_KEY is missing`      | Add the Tavily key to `.env`. Database questions can still be tested separately.                                        |
| `Database not found`             | Check that the `.db` file exists inside `databases/`. Run `python create_databases.py`.                                 |
| `no such table`                  | Confirm the table name in the database matches the configured table name.                                               |
| `FileNotFoundError` for a CSV    | Confirm the expected CSV filename and its location under `data/`.                                                       |
| `ModuleNotFoundError`            | Activate the project’s virtual environment and install `requirements.txt`.                                              |
| Streamlit syntax error           | Run `python -m py_compile app.py` to identify the file and line with a Python syntax problem.                           |
| Groq rate-limit error            | Check the current Groq account limits and reduce repeated requests if needed.                                           |
| Tavily search returns no results | Check the API key, query, allowed search domains, service status, and quota.                                            |
| SQL answer appears incorrect     | Inspect the captured SQL/tool activity and compare the result with a direct SQL or Pandas calculation.                  |

Useful verification commands:

``` bash
python --version
python -m pip check
python -m py_compile app.py
python -m py_compile main_agent.py sql_agent.py create_databases.py
```

------------------------------------------------------------------------

## Development roadmap

Potential next improvements:

- Dynamic charts generated from verified SQL query results.
- Separate answer, SQL, and web-source views.
- More detailed execution tracing and query validation.
- Persistent conversation history with a dedicated database.
- Exportable research reports.
- Automated tests for SQL results and tool-routing behavior.
- Deployment configuration and production-grade secret management.
- Improved dataset documentation, licensing review, and provenance
  tracking.

------------------------------------------------------------------------

## Acknowledgements and documentation

- [OpenAI Agents SDK](https://openai.github.io/openai-agents-python/)
- [Groq Documentation](https://console.groq.com/docs)
- [LangChain Documentation](https://python.langchain.com/docs/)
- [Streamlit Documentation](https://docs.streamlit.io/)
- [SQLAlchemy Documentation](https://docs.sqlalchemy.org/)
- [Tavily Documentation](https://docs.tavily.com/)
- [Pandas Documentation](https://pandas.pydata.org/docs/)

Dataset sources:

- [Heart Disease Dataset —
  Kaggle](https://www.kaggle.com/datasets/johnsmith88/heart-disease-dataset)
- [Cancer Prediction Dataset —
  Kaggle](https://www.kaggle.com/datasets/rabieelkharoua/cancer-prediction-dataset)
- [Pima Diabetes CSV copy — Plotly
  GitHub](https://github.com/plotly/datasets/blob/master/diabetes.csv)

------------------------------------------------------------------------

**Medora AI** — an educational project exploring multi-tool AI agents,
natural-language SQL, medical datasets, and web search.
