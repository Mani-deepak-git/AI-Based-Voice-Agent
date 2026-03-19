# Agentic Calendar RAG System

A production-ready, containerized agentic AI system that combines Retrieval-Augmented Generation (RAG) with Model Context Protocol (MCP) tools for Google Calendar integration. The system performs automatic self-evaluation to ensure deterministic, non-hallucinated responses.

## ⚡ Quick Start (Without Docker)

If you don't have Docker installed, you can run the application directly:

**Windows:**
```bash
cd agentic-calendar-rag
pip install -r requirements.txt
run.bat
```

**Linux/Mac:**
```bash
cd agentic-calendar-rag
pip3 install -r requirements.txt
chmod +x run.sh
./run.sh
```

**Note:** Set `OPENAI_API_KEY` environment variable for full LLM functionality (optional).

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    User Query                               │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│              Answer Generator                                │
│  ┌──────────────────┐         ┌──────────────────┐         │
│  │   RAG Retriever  │         │   MCP Server     │         │
│  │                  │         │                  │         │
│  │  ┌────────────┐  │         │  ┌────────────┐  │         │
│  │  │ Embeddings │  │         │  │  Calendar  │  │         │
│  │  └─────┬──────┘  │         │  │   Client   │  │         │
│  │        │         │         │  └─────┬──────┘  │         │
│  │  ┌─────▼──────┐  │         │        │         │         │
│  │  │ FAISS      │  │         │  ┌─────▼──────┐  │         │
│  │  │ Vector     │  │         │  │ Google API │  │         │
│  │  │ Store      │  │         │  └────────────┘  │         │
│  │  └────────────┘  │         └──────────────────┘         │
│  └──────────────────┘                                       │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│                    LLM (OpenAI)                              │
│         (with strict no-hallucination constraints)          │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│                   Evaluator                                  │
│  • Grounding Check                                           │
│  • Tool Usage Check                                          │
│  • Hallucination Detection                                   │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│              Final Answer + Evaluation                       │
└─────────────────────────────────────────────────────────────┘
```

## 📁 Project Structure

```
agentic-calendar-rag/
│
├── data/
│   └── docs/
│       ├── calendar_policy.txt
│       ├── scheduling_rules.txt
│       └── usage_guidelines.txt
│
├── rag/
│   ├── embeddings.py          # Sentence transformer embeddings
│   ├── retriever.py           # Document retrieval logic
│   └── vector_store.py        # FAISS vector store
│
├── mcp/
│   ├── google_calendar_server.py  # MCP server implementation
│   └── calendar_client.py         # Google Calendar API client
│
├── agent/
│   ├── answer_generator.py    # Answer generation with RAG + MCP
│   └── evaluator.py           # Self-evaluation module
│
├── app/
│   └── main.py                # Main application entry point
│
├── docker/
│   ├── Dockerfile
│   └── docker-compose.yml
│
├── requirements.txt
└── README.md
```

## 🚀 Setup

### Prerequisites

**For Docker deployment:**
- Docker and Docker Compose installed (or Docker Desktop with compose plugin)
- Google Cloud Project with Calendar API enabled
- OAuth 2.0 credentials file (`credentials.json`)
- OpenAI API key (optional, for LLM functionality)

**For local deployment (without Docker):**
- Python 3.11 or later
- pip package manager
- Google Cloud Project with Calendar API enabled
- OAuth 2.0 credentials file (`credentials.json`)
- OpenAI API key (optional, for LLM functionality)

### Step 1: Google Calendar API Setup

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing one
3. Enable the Google Calendar API
4. Create OAuth 2.0 credentials (Desktop application type)
5. Download credentials as `credentials.json`
6. Place `credentials.json` in the project root directory

### Step 2: Environment Variables

Create a `.env` file in the project root (optional, can also set in docker-compose.yml or as environment variables):

```bash
OPENAI_API_KEY=your_openai_api_key_here
```

### Step 3: Build and Run

**Option A: Using Docker (Recommended)**

```bash
# Navigate to project root
cd agentic-calendar-rag

# Build and start the container (modern Docker Compose syntax)
docker compose -f docker/docker-compose.yml up --build

# Or if using older Docker Compose standalone:
docker-compose -f docker/docker-compose.yml up --build
```

**Option B: Running Locally (Without Docker)**

If Docker is not available, you can run the application directly:

```bash
# Navigate to project root
cd agentic-calendar-rag

# Install dependencies
pip install -r requirements.txt

# Set environment variables (Windows PowerShell)
$env:OPENAI_API_KEY="your_openai_api_key_here"
$env:DOCS_PATH="data/docs"
$env:GOOGLE_CREDENTIALS_PATH="credentials.json"

# Run the application
python app/main.py
```

For Linux/Mac:
```bash
export OPENAI_API_KEY="your_openai_api_key_here"
export DOCS_PATH="data/docs"
export GOOGLE_CREDENTIALS_PATH="credentials.json"
python app/main.py
```

The application will:
1. Load documents from `/data/docs`
2. Generate embeddings and build FAISS index
3. Initialize Google Calendar MCP server
4. Start interactive query interface

### Step 4: First Run Authentication

On first run, the Google Calendar client will:
1. Open a browser window for OAuth authentication
2. Request calendar access permissions
3. Save token to `token.json` for future use

## 📝 Example Queries

### Calendar Operations

```
List my meetings next week
```

```
Search for project review meetings
```

```
Create a meeting tomorrow at 3pm
```

```
What are my events this week?
```

### Knowledge Base Queries

```
What rules govern scheduling meetings?
```

```
What are the scheduling rules for recurring meetings?
```

```
What are the calendar usage guidelines?
```

```
What is the policy for meeting duration?
```

## 🔌 MCP Tools

The system implements 4 MCP tools for Google Calendar:

### 1. `list_events`

**Inputs:**
- `start_date` (string): Start date in YYYY-MM-DD format
- `end_date` (string): End date in YYYY-MM-DD format

**Behavior:** Returns all Google Calendar events in the specified date range.

**Example:**
```python
{
  "start_date": "2024-01-15",
  "end_date": "2024-01-22"
}
```

### 2. `get_event_details`

**Inputs:**
- `event_id` (string): ID of the event to retrieve

**Behavior:** Returns detailed information about a specific event (title, time, description, location).

**Example:**
```python
{
  "event_id": "abc123xyz"
}
```

### 3. `search_events`

**Inputs:**
- `keyword` (string): Keyword to search for in event titles and descriptions

**Behavior:** Searches events by keyword across titles and descriptions.

**Example:**
```python
{
  "keyword": "project review"
}
```

### 4. `create_event`

**Inputs:**
- `title` (string): Event title
- `date` (string): Date in YYYY-MM-DD format
- `start_time` (string): Start time in HH:MM format (24-hour)
- `end_time` (string): End time in HH:MM format (24-hour)
- `description` (string, optional): Event description
- `location` (string, optional): Event location

**Behavior:**
1. Checks availability for the requested time slot
2. Rejects if conflict exists
3. Creates event if available

**Example:**
```python
{
  "title": "Team Meeting",
  "date": "2024-01-20",
  "start_time": "14:00",
  "end_time": "15:00",
  "description": "Weekly team sync",
  "location": "Conference Room A"
}
```

## 🧠 RAG System

### Document Processing

1. **Loading:** Documents are loaded from `/data/docs` directory
2. **Chunking:** Text is split into overlapping chunks (200 chars, 50 char overlap)
3. **Embedding:** Chunks are embedded using `sentence-transformers` (all-MiniLM-L6-v2)
4. **Indexing:** Embeddings are stored in FAISS vector store
5. **Retrieval:** Top-k (default: 5) most relevant chunks are retrieved for each query

### No Hallucination Enforcement

- **Strict Context:** Only retrieved context is passed to LLM
- **Validation:** Answers are validated against retrieved context
- **Fallback:** If no context found, returns "Information not found in the knowledge base."
- **Low Temperature:** LLM uses temperature=0.1 for deterministic responses

## 🤖 Self-Evaluation

The evaluator performs three checks:

### 1. Grounding Check

Verifies that the answer is grounded in retrieved documents:
- Checks if answer references content from context
- Validates that "not found" responses are appropriate
- Scores based on overlap between answer and context

### 2. Tool Usage Check

Verifies that correct MCP tools were used:
- Determines expected tools based on query
- Checks if tools executed successfully
- Validates tool selection appropriateness

### 3. Hallucination Detection

Detects fabricated information:
- Checks for common hallucination patterns
- Validates that answers without context are rejected
- Ensures no external knowledge is used

### Evaluation Output Format

```json
{
  "confidence_score": 0.85,
  "explanation": "Overall confidence: 0.85\n\nGrounding check: 0.90 - Answer is well grounded in retrieved documents\nTool usage check: 0.80 - MCP tools were correctly used\nHallucination check: 0.85 - No fabricated information detected\n\nSources referenced: calendar_policy.txt, scheduling_rules.txt\n\nTools used: list_events",
  "references": [
    "Document: calendar_policy.txt",
    "Document: scheduling_rules.txt",
    "MCP Tool: list_events (successful)"
  ],
  "result": "PASS"
}
```

**Result Values:**
- `PASS`: Confidence score >= 0.7
- `FAIL`: Confidence score < 0.7

## 🐳 Docker Configuration

### Dockerfile

- Base image: `python:3.11-slim`
- Installs system dependencies and Python packages
- Sets up working directory and environment variables
- Exposes port 8000 (for future web interface)

### Docker Compose

- Mounts data directory for documents
- Mounts credentials.json for Google Calendar API
- Mounts token.json for OAuth token persistence
- Supports environment variables for configuration

## 🎯 Design Decisions

### 1. Modular Architecture

- **Separation of Concerns:** RAG, MCP, and evaluation are separate modules
- **Testability:** Each component can be tested independently
- **Maintainability:** Clear boundaries between components

### 2. Deterministic Responses

- **Low Temperature:** LLM uses temperature=0.1
- **Strict Prompts:** Explicit instructions to avoid hallucination
- **Validation:** Post-processing validation of answers
- **Fallback:** Rule-based fallback when LLM unavailable

### 3. Self-Evaluation

- **Multi-Factor:** Three independent checks (grounding, tools, hallucination)
- **Transparent:** Detailed explanation of evaluation results
- **Actionable:** Clear PASS/FAIL with confidence scores

### 4. Error Handling

- **Graceful Degradation:** System works even if Google Calendar API unavailable
- **Clear Messages:** User-friendly error messages
- **Logging:** Detailed error logging for debugging

### 5. Containerization

- **Single Command:** `docker compose up` (or `docker-compose up` for legacy) starts everything
- **Volume Mounts:** Data and credentials mounted from host
- **Environment Variables:** Configuration via environment variables

## ⚠️ Limitations

1. **Google Calendar Authentication:**
   - Requires manual OAuth flow on first run
   - Token must be persisted for subsequent runs
   - Browser required for initial authentication

2. **LLM Dependency:**
   - Requires OpenAI API key for full functionality
   - Falls back to rule-based generation if unavailable
   - API costs apply for LLM calls

3. **Document Format:**
   - Currently supports only `.txt` files
   - Chunking is simple character-based (not semantic)
   - No support for PDF, DOCX, or other formats

4. **Query Understanding:**
   - Date/time extraction is basic (supports common phrases)
   - Complex queries may require refinement
   - No natural language date parsing library

5. **Evaluation:**
   - Evaluation heuristics are simple
   - May not catch all hallucination cases
   - Confidence scores are approximate

6. **Scalability:**
   - FAISS index is in-memory (not persisted)
   - Re-indexing required on each startup
   - Not optimized for large document collections

## 🔧 Configuration

### Environment Variables

- `OPENAI_API_KEY`: OpenAI API key for LLM
- `DOCS_PATH`: Path to documents directory (default: `/data/docs`)
- `GOOGLE_CREDENTIALS_PATH`: Path to Google OAuth credentials (default: `credentials.json`)

### RAG Parameters

In `rag/retriever.py`:
- `chunk_size`: Size of text chunks (default: 200)
- `chunk_overlap`: Overlap between chunks (default: 50)
- `top_k`: Number of chunks to retrieve (default: 5)

### Evaluation Threshold

In `agent/evaluator.py`:
- `confidence_threshold`: Minimum score for PASS (default: 0.7)

## 📚 Knowledge Base Documents

The system includes three sample documents:

1. **calendar_policy.txt**: Meeting scheduling rules, availability windows, conflict resolution
2. **scheduling_rules.txt**: Time block requirements, meeting frequency, buffer time rules
3. **usage_guidelines.txt**: Best practices, search guidelines, privacy considerations

## 🧪 Testing

### Manual Testing

Run the application and test with various queries:

**With Docker:**
```bash
# Modern Docker Compose (recommended)
docker compose -f docker/docker-compose.yml up

# Legacy Docker Compose (if using standalone docker-compose)
docker-compose -f docker/docker-compose.yml up
```

**Without Docker:**
```bash
# Windows
run.bat
# or
python app/main.py

# Linux/Mac
./run.sh
# or
python3 app/main.py
```

### Example Test Cases

1. **Calendar Query:**
   - Query: "List my meetings next week"
   - Expected: Calls `list_events` tool, returns formatted list
   - Evaluation: Should PASS with high confidence

2. **Knowledge Base Query:**
   - Query: "What are the scheduling rules?"
   - Expected: Retrieves relevant chunks, generates answer
   - Evaluation: Should PASS if documents contain rules

3. **Invalid Query:**
   - Query: "What is the weather today?"
   - Expected: Returns "Information not found in the knowledge base."
   - Evaluation: Should PASS (correctly rejects)

4. **Event Creation:**
   - Query: "Create a meeting tomorrow at 3pm"
   - Expected: Checks availability, creates event if available
   - Evaluation: Should PASS if tool executes successfully

## 📄 License

This project is created for an internship take-home assignment.

## 👤 Author

Senior AI Platform Engineer

---

**Note:** This system is designed for demonstration purposes. For production use, additional security measures, error handling, and scalability improvements would be required.

