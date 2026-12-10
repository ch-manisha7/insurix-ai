# Insurix AI – Agentic Insurance Implementation & Configuration System

An AI-powered insurance implementation system that uses agentic AI workflows, Large Language Models (LLMs), and Retrieval-Augmented Generation (RAG) to analyze insurance policy documents, extract requirements, validate business rules, and generate configuration recommendations.

## Overview

Insurance policy implementation requires analyzing complex documents, identifying business requirements, validating conditions, and translating policy information into structured system configurations.

**Insurix AI** streamlines this process through a multi-agent architecture powered by Groq LLM and LangGraph.

The system processes uploaded insurance policy documents through specialized AI agents, evaluates the quality of generated recommendations, and incorporates human approval to ensure reliable and traceable implementation decisions.

## Key Features

- **Policy Document Processing:** Upload and process insurance policy documents.
- **Requirement Extraction:** Extract coverage conditions, eligibility criteria, exclusions, claims requirements, and billing rules.
- **Business Rule Validation:** Identify missing information, ambiguities, and conflicting requirements.
- **Configuration Recommendations:** Generate structured configuration suggestions based on extracted policy requirements.
- **Quality Evaluation:** Evaluate evidence support and identify recommendations requiring clarification.
- **Human-in-the-Loop Review:** Allow authorized reviewers to approve or reject AI-generated results.
- **Audit Logging:** Maintain traceable records of workflow execution and reviewer decisions.
- **Interactive Dashboard:** Monitor projects, requirements, recommendations, validation results, quality scores, and audit history.

## System Architecture

```text
              Insurance Policy Document
                        |
                        v
                Document Retrieval
                        |
                        v
              Requirement Extraction
                        |
                        v
              Business Rule Validation
                        |
                        v
           Configuration Recommendation
                        |
                        v
                Quality Evaluation
                        |
                        v
                  Human Review
                        |
                        v
                  Audit Logging
                        |
                        v
                Workflow Completion
```

## AI Agent Modules

| Agent / Module | Responsibility |
|---|---|
| Document Retrieval | Retrieves relevant information from policy documents using RAG. |
| Requirement Agent | Extracts structured insurance requirements. |
| Validation Agent | Identifies missing information, ambiguities, and business rule conflicts. |
| Configuration Agent | Generates configuration recommendations. |
| Quality Agent | Evaluates recommendation quality and evidence support. |
| Review Agent | Supports human review and approval decisions. |
| Audit Agent | Records workflow activities and execution status. |

## Technology Stack

| Category | Technologies |
|---|---|
| Programming Language | Python |
| Backend Framework | FastAPI |
| Frontend Framework | Streamlit |
| LLM Integration | Groq API |
| Agent Orchestration | LangGraph |
| Retrieval Architecture | Retrieval-Augmented Generation (RAG) |
| Vector Search | FAISS |
| Database | SQLite |
| API Documentation | Swagger / OpenAPI |

## Project Structure

```text
insurix-ai/
│
├── backend/
│   ├── app/
│   │   ├── agents/
│   │   │   ├── audit_agent.py
│   │   │   ├── configuration_agent.py
│   │   │   ├── llm_service.py
│   │   │   ├── quality_agent.py
│   │   │   ├── requirement_agent.py
│   │   │   ├── review_agent.py
│   │   │   └── validation_agent.py
│   │   │
│   │   ├── api/
│   │   ├── models/
│   │   ├── rag/
│   │   └── workflow/
│   │
│   ├── data/
│   ├── venv/
│   ├── frontend.py
│   │
│   ├── test_audit_agent.py
│   ├── test_configuration_agent.py
│   ├── test_groq.py
│   ├── test_quality_agent.py
│   ├── test_requirement_agent.py
│   ├── test_retriever.py
│   ├── test_review_agent.py
│   ├── test_validation_agent.py
│   └── test_vector_store.py
│
├── .gitignore
├── README.md
└── requirements.txt
```

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/insurix-ai.git
cd insurix-ai
```

### 2. Create a Virtual Environment

```bash
python -m venv .venv
```

Activate the environment on Windows:

```bash
.venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Configure your Groq API key using the environment configuration expected by the backend.

Example:

```env
GROQ_API_KEY=your_groq_api_key
```

Never upload your actual API key or `.env` file to GitHub.

### 5. Start the Backend

Open a terminal:

```bash
cd backend
```

Run the FastAPI application:

```bash
uvicorn app.main:app --reload
```

Backend URL:

http://127.0.0.1:8000

API documentation:

http://127.0.0.1:8000/docs

### 6. Start the Frontend

Open another terminal from the repository root, activate the virtual environment, and run:

```bash
streamlit run backend/frontend.py
```

The Insurix AI dashboard will be available in your browser.

## Application Workflow

### 1. Document Retrieval
Processes uploaded insurance documents and retrieves relevant information for analysis.

### 2. Requirement Extraction
Uses an LLM-powered agent to identify and structure insurance requirements.

### 3. Business Rule Validation
Checks extracted requirements for missing information, ambiguities, and potential conflicts.

### 4. Configuration Recommendation
Generates configuration suggestions based on the extracted and validated requirements.

### 5. Quality Evaluation
Evaluates recommendation evidence support and highlights areas requiring clarification.

### 6. Human Review
Provides a review stage where authorized users can approve or reject workflow results.

### 7. Audit Logging
Maintains an execution history of workflow stages, agent activities, and human review decisions.

## Dashboard Modules

- Dashboard
- Upload Policy
- Requirements
- Configuration Recommendations
- Quality & Validation
- Human Review
- Audit History

## Testing

The project includes individual test scripts for important components, including:

- Audit Agent
- Configuration Agent
- Groq Integration
- Quality Agent
- Requirement Agent
- Document Retriever
- Review Agent
- Validation Agent
- Vector Store

Run individual tests from the backend directory using Python.

Example:

```bash
python test_audit_agent.py
```

## Future Enhancements

- Advanced policy comparison and change detection.
- Automated configuration export.
- Integration with insurance policy administration platforms.
- Enhanced workflow analytics and reporting.
- Improved reviewer collaboration.

## Disclaimer

Insurix AI is an AI-assisted insurance policy analysis and configuration recommendation system. AI-generated outputs require validation and approval by authorized human reviewers before actual implementation.

---

**Developed as an Agentic AI project using Python, FastAPI, LangGraph, Groq LLM, RAG, FAISS, SQLite, and Streamlit.**