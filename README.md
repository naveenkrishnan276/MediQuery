# Patient Health Record Assistant (RAG-based Clinical Summary System)

An advanced Retrieval-Augmented Generation (RAG) assistant designed to retrieve, organize, and summarize Patient Health Records (PHR) following strict medical standards and formatting rules.

## 🚀 Key Features

- **Semantic Retrieval**: Uses `SentenceTransformers` (`all-MiniLM-L6-v2`) and a persistent `ChromaDB` vector store to retrieve highly relevant patient records based on natural language queries.
- **Crisp Medical Layout**: Formats summaries to professional medical standards, placing a concise clinical narrative summary at the top (without headings) to serve as a high-level overview.
- **Structured Clinical Sections**: Groups patient details into clean, expandable sections:
  - **Patient Profile**: Demographics, identifiers, contact information, and primary care provider.
  - **Clinical Conditions & Allergies**: Active diagnoses and allergy profiles.
  - **Current Medication Regimen**: Dosage, frequency, and start dates.
  - **Lab Investigations & Vitals**: Key laboratory test values, reference ranges, status, and vital signs.
  - **Clinical Encounters & Timeline**: History of medical visits, dates, departments, and clinical findings.
- **Thinking Token Filtration**: Automatically strips out `<think>...</think>` tags and reasoning loops in post-processing to ensure the user interface is never cluttered with raw LLM scratchpads.
- **Offline Fallback Engine**: If the local LLM server is offline, the backend executes rule-based offline parsing of the ChromaDB context, rendering a matching clinical format.
- **Modern User Interface**: A React + Vite frontend styled with Tailwind CSS, providing search history, simulated retrieval logs, query statistics, and interactive, expandable clinical section cards.

---

## 🏗️ Project Architecture

```mermaid
graph TD
    A[React Frontend] -->|POST /api/query| B[Flask Backend API]
    B --> C[RAG Pipeline]
    C -->|Query Embeddings| D[(ChromaDB Vector Store)]
    C -->|Build Context| E[Prompt Builder]
    E -->|Format Context| F[Response Generator]
    F -->|Chat Completion Request| G[LM Studio Local Server]
    G -->|Response with <think>| F
    F -->|Post-Process & Filter <think>| B
    B -->|Clean Clinical Response| A
```

### File Structure
- `backend/app.py`: Flask REST API serving endpoints for patients list, individual details, query resolution, and rebuilding vector embeddings.
- `rag_engine/prompt_builder.py`: Contains the clinical instruction prompt template and builds the customized context payload.
- `rag_engine/response_generator.py`: Handles model invocation, thinking-token extraction, clinical disclaimer appending, and offline backup parsing.
- `rag_engine/llm_loader.py`: Reusable loader implementing an HTTP-compatible client for LM Studio.
- `retrieval/retriever.py` & `retrieval_utils.py`: Query processing and semantic lookup matching patient records.
- `vector_embedding/`: Scripts for processing JSON files into SentenceTransformer embeddings and initializing ChromaDB collections.
- `frontend/`: Single Page Application (SPA) built using React, Vite, and Tailwind CSS.

---

## 🛠️ Setup & Installation

### 1. Backend Environment Setup
Ensure you have Python 3.9+ installed. Run the following inside the project root:

```bash
# Create and activate virtual environment (Windows)
python -m venv venv
venv\Scripts\activate

# Install required packages
pip install -r requirements.txt
```

### 2. Configure LM Studio
1. Start **LM Studio**.
2. Download and load your model (e.g., `qwen/qwen3-4b` or any compatible Chat LLM).
3. Start the **Local Inference Server** (usually runs on `http://127.0.0.1:1234`).
4. Set the environment variables in your terminal if utilizing non-default configurations:
   ```bash
   set LM_STUDIO_BASE_URL=http://127.0.0.1:1234/v1
   set LM_STUDIO_MODEL_NAME=your-loaded-model-name
   ```

### 3. Run Backend Server
From the `backend` folder:
```bash
venv\Scripts\python app.py
```
*The server will start on `http://localhost:5000`. If ChromaDB is missing, it will automatically parse the source dataset `data/patient_records_50.json` and generate the vector embeddings.*

### 4. Run Frontend App
From the `frontend` folder:
```bash
npm install
npm run dev
```
*The web dashboard will be available locally at `http://localhost:5173`.*

---

## 🔌 API Documentation

### `POST /api/query`
Executes RAG pipeline queries.
- **Request Body**:
  ```json
  {
    "query": "Summarize Patient P009"
  }
  ```
- **Response Shape**:
  ```json
  {
    "answer": "A 27-year-old male with Type 2 Diabetes... \n\n# Patient Profile \n- ...",
    "retrieved_docs": 1,
    "doc_ids": ["doc_P009"],
    "retrieval_time": 0.045,
    "generation_time": 8.42
  }
  ```

### `GET /api/patients`
Retrieves a list of all patients. Supports optional `?search=` and `?condition=` query filters.

### `GET /api/patients/<patient_id>`
Retrieves full clinical records for a specific patient ID.

---

## 🩺 Clinical Formatting Guidelines

To maintain clinical utility, the LLM prompt enforces the following guidelines:
1. **Source Grounding**: Output is strictly limited to retrieved patient records; no external inferences or diagnostics are made.
2. **Missing Fields**: Missing parameters (e.g., vital signs, date of birth) are listed collectively under the **Data Quality & Missing Fields** section to prevent layout pollution.
3. **Preserve Integrity**: Medication dosages, laboratory values, dates, and names are written exactly as they exist in the raw record.
4. **Professional Safety**: Every response appends a standardized medical clinical disclaimer reminding practitioners that final decisions must be made by qualified healthcare professionals.
