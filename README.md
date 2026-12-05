# VOC Copilot — AI-Powered Voice of Customer Intelligence

<p align="center">
  <strong>Listen to customers. Discover what matters. Build better products.</strong>
</p>

<p align="center">
  An AI-powered Voice of Customer intelligence platform built around Microsoft Copilot, transforming customer feedback into structured product insights and actionable improvement opportunities.
</p>

<p align="center">
  <a href="https://voc-copilot-rho.vercel.app/"><strong>Live Demo</strong></a>
  &nbsp; • &nbsp;
  <a href="#problem-statement">Problem Statement</a>
  &nbsp; • &nbsp;
  <a href="#solution">Solution</a>
  &nbsp; • &nbsp;
  <a href="#architecture">Architecture</a>
  &nbsp; • &nbsp;
  <a href="#roadmap">Roadmap</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12+-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python"/>
  <img src="https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI"/>
  <img src="https://img.shields.io/badge/Next.js-Frontend-000000?style=for-the-badge&logo=nextdotjs&logoColor=white" alt="Next.js"/>
  <img src="https://img.shields.io/badge/PostgreSQL-Database-4169E1?style=for-the-badge&logo=postgresql&logoColor=white" alt="PostgreSQL"/>
  <img src="https://img.shields.io/badge/Supabase-Database%20Hosting-3FCF8E?style=for-the-badge&logo=supabase&logoColor=white" alt="Supabase"/>
  <img src="https://img.shields.io/badge/AI-Driven-8A2BE2?style=for-the-badge" alt="AI Driven"/>
</p>

---

## Overview

Customer feedback is one of the most valuable sources of product intelligence.

Every day, users share their experiences through app reviews, online discussions, comments, and feedback platforms. Hidden within this unstructured information are valuable signals about product usability, performance, reliability, customer expectations, and unmet needs.

However, collecting feedback is only the first step.

The real challenge is understanding thousands of customer opinions, identifying recurring problems, distinguishing isolated complaints from widespread issues, and translating these findings into meaningful product decisions.

**VOC Copilot** is an AI-powered Voice of Customer intelligence MVP designed to address this challenge through the lens of Microsoft Copilot.

It aims to transform unstructured customer feedback into organized, searchable, and actionable product intelligence.

Rather than simply displaying customer reviews, the platform focuses on understanding:

- What are customers dissatisfied with?
- Which problems repeatedly affect users?
- What features are customers requesting?
- Which aspects of the product are working well?
- What should the product team prioritize next?

**The goal: Move from reading customer feedback to making better product decisions.**

---

## Live Application

**Live Demo:** https://voc-copilot-rho.vercel.app/

The application is deployed using:

| Component | Platform |
|---|---|
| Frontend | Vercel |
| Backend | Render |
| Database | Supabase PostgreSQL |
| Source Control | GitHub |

*The live application reflects the currently implemented features and configured integrations.*

---

# Problem Statement

Microsoft Copilot operates in a competitive AI assistant ecosystem where customer expectations evolve rapidly.

Users evaluate AI assistants across multiple dimensions, including:

- Response accuracy and usefulness.
- Reliability and application stability.
- Response speed.
- User interface and usability.
- Personalization.
- Feature availability.
- Integration with other services.
- Pricing and perceived value.

Customer reviews can reveal these experiences, but raw feedback is often difficult to interpret at scale.

Consider these example customer comments:

| Customer feedback | Potential underlying issue |
|---|---|
| "The app keeps crashing." | Application reliability |
| "It takes forever to generate a response." | Response latency |
| "The answers are sometimes inaccurate." | Response quality |
| "I cannot find the feature I need." | Discoverability and UX |
| "It was better before the update." | Regression or product change |

These comments may describe related underlying problems despite using different language.

A product team needs more than a list of complaints. It needs a structured understanding of the frequency, impact, and context of customer problems.

## The product opportunity

Build a system that can:

1. Collect customer feedback.
2. Organize unstructured reviews.
3. Identify sentiment and recurring themes.
4. Discover related customer pain points.
5. Make feedback searchable by meaning.
6. Surface evidence-backed product improvement opportunities.

---

# Solution

VOC Copilot aims to provide a unified workspace for analysing Microsoft Copilot customer feedback.

The system combines review ingestion, data processing, semantic representations, and product-oriented analysis to make customer feedback easier to understand.

## Core Capabilities

### 1. Customer Review Collection

Collect feedback from supported external sources through source-specific ingestion workflows.

The project includes work on:

- Google Play Store reviews.
- YouTube comments.
- GitHub feedback and issues.

Additional platforms can be integrated as access and implementation permit.

The objective is to consolidate customer feedback into a common structure while retaining source attribution and original review information.

### 2. AI-Assisted Feedback Analysis

Customer reviews frequently contain multiple opinions, complaints, and suggestions in a single piece of text.

AI-assisted processing can help identify:

- Positive and negative sentiment.
- Product complaints.
- Feature requests.
- Usability concerns.
- Performance issues.
- Reliability problems.
- Emerging customer expectations.

This helps transform unstructured feedback into information that product teams can investigate.

### 3. Problem Discovery and Clustering

Different users may describe the same underlying problem using completely different language.

For example:

- "The application freezes."
- "It stops responding randomly."
- "I have to restart the app frequently."

These may indicate a common reliability issue.

VOC Copilot uses semantic representations and problem-grouping workflows to help discover related feedback.

The goal is to identify recurring customer pain points rather than treating every review as an isolated complaint.

### 4. Semantic Search

Traditional keyword search depends on exact words or phrases.

Semantic search aims to retrieve reviews based on contextual meaning.

For example, a search for:

`performance and application responsiveness`

could help surface reviews mentioning slow loading, freezing, delays, or unexpected application behaviour.

The project includes work with sentence-transformer embeddings and semantic retrieval.

### 5. Product Feedback Intelligence

VOC Copilot is designed to organize feedback around the product being analysed.

This creates a foundation for:

- Product-level feedback exploration.
- Source-wise review analysis.
- Historical feedback tracking.
- Customer pain-point discovery.
- Product improvement research.

### 6. Review Deduplication

Repeated ingestion should not unnecessarily introduce duplicate reviews.

The ingestion workflow includes deduplication functionality to help maintain data quality.

The long-term objective is to use source-specific identifiers and reliable incremental fetching to prevent repeated imports.

### 7. Genuine and Demo Data Separation

Sample data can help demonstrate and test application functionality, but it must never be mistaken for actual customer feedback.

VOC Copilot distinguishes genuine and demo/sample records so that analysis can be interpreted appropriately.

This is particularly important when evaluating review counts, sentiment, and problem frequency.

---

# Product Management Perspective

VOC Copilot is not intended to be just another review dashboard.

It is designed around a product management workflow.

<details>
<summary><strong>Feedback-to-decision workflow</strong></summary>

1. **Listen:** Collect customer feedback from available sources.
2. **Understand:** Analyse sentiment, themes, and customer expectations.
3. **Discover:** Identify recurring problems and unmet needs.
4. **Prioritize:** Investigate which issues deserve product attention.
5. **Decide:** Translate customer evidence into potential product improvements.
6. **Measure:** Track whether future product changes improve customer experience.

</details>

## Example Product Management Scenario

Suppose Microsoft Copilot receives several complaints related to application responsiveness.

Instead of reviewing each comment independently, a product team could use VOC Copilot to investigate:

| Product question | Potential insight |
|---|---|
| What is the recurring complaint? | Slow or inconsistent response times |
| What are users experiencing? | Delays during interactions |
| Is the problem isolated? | Investigate frequency across reviews |
| What might be affected? | User satisfaction and engagement |
| What should be investigated? | Performance across devices and network conditions |
| What could be measured? | Response latency and user-reported reliability |

These are illustrative examples, not claims about measured Microsoft Copilot performance.

**The intended outcome is evidence-driven product prioritization rather than intuition-based decision-making.**

---

# Technology Stack

VOC Copilot combines modern web development, backend engineering, database management, and machine-learning technologies.

| Layer | Technology | Purpose |
|---|---|---|
| Frontend | Next.js | Interactive web application |
| Frontend Language | TypeScript | Type-safe frontend development |
| Backend | FastAPI | REST API and backend services |
| Backend Language | Python | Data processing and AI workflows |
| Database | PostgreSQL | Persistent relational storage |
| Database Hosting | Supabase | Managed PostgreSQL |
| Embeddings | Sentence Transformers | Semantic representations |
| AI / ML | Python ML ecosystem | Feedback analysis |
| Deployment | Vercel | Frontend hosting |
| Deployment | Render | Backend hosting |
| CI | GitHub Actions | Automated validation |
| Version Control | Git and GitHub | Source control |

---

# Architecture

## High-Level Architecture

```mermaid
flowchart TD
    A[Customer Feedback Sources]

    A1[Google Play]
    A2[YouTube]
    A3[GitHub]
    A4[Future Review Sources]

    A --> A1
    A --> A2
    A --> A3
    A --> A4

    B[Source-Specific Ingestion]
    C[Review Normalization]
    D[Validation and Deduplication]
    E[AI / NLP Processing]
    F[Semantic Embeddings]
    G[(Supabase PostgreSQL)]
    H[FastAPI Backend]
    I[Next.js Frontend]
    J[Product Intelligence Dashboard]

    A1 --> B
    A2 --> B
    A3 --> B
    A4 --> B

    B --> C
    C --> D
    D --> E
    E --> F
    F --> G
    D --> G
    G --> H
    H --> I
    I --> J
```

## Application Architecture

```mermaid
flowchart LR
    U[User / Browser]

    subgraph Frontend
        N[Next.js Application]
        API[API Client]
    end

    subgraph Backend
        F[FastAPI]
        R[Review Services]
        ING[Ingestion Services]
        AI[AI / NLP Services]
    end

    subgraph Database
        DB[(Supabase PostgreSQL)]
    end

    U --> N
    N --> API
    API --> F
    F --> R
    F --> ING
    F --> AI
    R --> DB
    ING --> DB
    AI --> DB
```

## Data Flow

1. External platforms provide accessible customer feedback.
2. Source-specific ingestion modules retrieve available feedback.
3. Reviews are normalized into a consistent internal structure.
4. Validation and deduplication help maintain data quality.
5. AI/NLP components process feedback where enabled.
6. Review records and associated information are stored in Supabase PostgreSQL.
7. FastAPI exposes relevant information through backend endpoints.
8. Next.js retrieves and displays the information.

---

# Database and Data Management

VOC Copilot uses Supabase-hosted PostgreSQL as its persistent data layer.

Supabase provides managed PostgreSQL infrastructure, allowing the backend and ingestion scripts to access a shared database.

### Why PostgreSQL?

- Relational data storage.
- Structured querying.
- Indexing and filtering.
- Transaction support.
- Compatibility with Python backend frameworks.
- A foundation for analytical workloads.

### Data management objectives

- Preserve review source information.
- Maintain consistent review structures.
- Prevent unnecessary duplicates.
- Separate genuine and sample data.
- Support product-specific analysis.
- Retain historical feedback for future trend analysis.

**Important:** Supabase does not independently fetch customer reviews. External ingestion code or scheduled jobs must retrieve reviews and write them into the database.

---

# Project Structure

The repository follows a separated frontend/backend architecture.

```text
voc-copilot/
│
├── backend/
│   ├── app/
│   │   ├── agents/
│   │   ├── api/
│   │   ├── ...
│   │   ├── config.py
│   │   └── main.py
│   │
│   ├── requirements-api.txt
│   └── ...
│
├── frontend/
│   ├── app/
│   ├── components/
│   ├── ...
│   └── package.json
│
├── scripts/
│   ├── ingest.py
│   └── ...
│
├── .github/
│   └── workflows/
│
├── .gitignore
└── README.md
```

*This is an illustrative overview. Refer to the repository for the complete current file structure.*

---

# Getting Started

## Prerequisites

- Python 3.12
- Node.js and npm
- Git
- Supabase PostgreSQL project
- Required API credentials for enabled integrations

## 1. Clone the Repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd voc-copilot
```

## 2. Backend Setup

Navigate to the backend:

```bash
cd backend
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate on Windows:

```powershell
.venv\Scripts\activate
```

Activate on macOS/Linux:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements-api.txt
```

### Environment Configuration

Create the backend `.env` file in the location expected by the configuration system.

Example:

```env
DATABASE_URL=your_supabase_postgresql_connection_string

GEMINI_API_KEY=
YOUTUBE_API_KEY=

REDDIT_CLIENT_ID=
REDDIT_CLIENT_SECRET=

GITHUB_TOKEN=

ENABLE_GOOGLE_PLAY=false
GOOGLE_PLAY_APP_ID=com.microsoft.copilot

SEMANTIC_SEARCH_ENABLED=true
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2

CORS_ORIGINS=http://localhost:3000
```

Only configure credentials for integrations you intend to use.

Never commit private credentials or `.env` files to GitHub.

Start the backend:

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Backend:

http://127.0.0.1:8000

API documentation:

http://127.0.0.1:8000/docs

## 3. Frontend Setup

Open another terminal:

```bash
cd frontend
```

Install dependencies:

```bash
npm install
```

Create `.env.local`:

```env
NEXT_PUBLIC_API_URL=http://127.0.0.1:8000
```

Start the frontend:

```bash
npm run dev
```

Frontend:

http://localhost:3000

---

# Review Ingestion

The project includes ingestion workflows for collecting feedback from supported sources.

For example, Google Play ingestion can be initiated using the existing ingestion script.

From the repository root:

```bash
python scripts/ingest.py --source google_play --limit 20
```

The command requests up to 20 reviews through the configured Google Play integration.

Before running ingestion, ensure:

- Dependencies are installed.
- The source is enabled.
- Required environment variables are configured.
- The database is reachable.
- Platform-specific access requirements are satisfied.

## Future ingestion improvements

- Incremental review fetching.
- Reliable pagination.
- Source-specific rate-limit handling.
- Retry mechanisms.
- Automated scheduling.
- Better ingestion observability.
- Additional legitimate review integrations.

---

# Deployment

The current deployment architecture separates the frontend, backend, and database.

| Component | Deployment | Responsibility |
|---|---|---|
| Frontend | Vercel | Hosts Next.js |
| Backend | Render | Runs FastAPI |
| Database | Supabase | Hosts PostgreSQL |

## Frontend — Vercel

Live application:

https://voc-copilot-rho.vercel.app/

Required environment variable:

```env
NEXT_PUBLIC_API_URL=<YOUR_RENDER_BACKEND_URL>
```

This should point to the deployed FastAPI backend base URL.

## Backend — Render

Current backend deployment configuration:

```text
Runtime: Python 3
Python Version: 3.12.13
Root Directory: backend
Build Command: pip install -r requirements-api.txt
Start Command: uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

Important environment variables:

```env
DATABASE_URL=<YOUR_SUPABASE_DATABASE_URL>
CORS_ORIGINS=https://voc-copilot-rho.vercel.app
```

Additional API credentials should be configured through Render environment settings when needed.

## Database — Supabase

Supabase hosts the PostgreSQL database.

The backend connects through the configured `DATABASE_URL`.

## CI/CD

GitHub Actions is used for automated validation workflows.

Code changes pushed to the configured repository branches can trigger CI workflows and deployment updates, depending on the respective GitHub, Render, and Vercel configurations.

---

# Security Considerations

- Store private API credentials in environment variables.
- Never commit `.env` files.
- Never expose private API keys using `NEXT_PUBLIC_` variables.
- Validate data retrieved from external sources.
- Handle API failures and rate limits gracefully.
- Apply appropriate database access restrictions.
- Avoid unnecessary collection of personal information.
- Respect the terms and conditions of external platforms.
- Keep development and production credentials separate.

---

# Current Development Status

VOC Copilot is an actively evolving MVP.

The following table describes the known project state and planned areas of development.

| Component | Status |
|---|---|
| Next.js frontend | Deployed |
| FastAPI backend | Deployed |
| Supabase PostgreSQL | Configured |
| Frontend/backend communication | Working |
| GitHub repository | Configured |
| GitHub Actions CI | Previously passing |
| Google Play ingestion | Implemented and tested locally |
| YouTube integration | Existing project integration |
| GitHub feedback integration | Existing project integration |
| Review deduplication | Existing ingestion functionality |
| Semantic embeddings | Existing project capability |
| Automated multi-source scheduling | Further development |
| Expanded review-source coverage | Planned |
| Advanced issue prioritization | Planned |
| Emerging issue detection | Planned |

*An existing integration does not necessarily mean that its production credentials are configured or that automated ingestion is active.*

---

# Future Scalability

Although the current MVP focuses on Microsoft Copilot, the underlying concept is not limited to a single AI product.

The architecture can be extended to support additional products and feedback sources without changing the core Voice of Customer workflow.

## Potential future product coverage

- ChatGPT
- Google Gemini
- Claude
- Perplexity
- Notion
- Slack
- Other software and mobile applications

## Potential future review sources

| Platform | Potential feedback |
|---|---|
| Google Play | Mobile application reviews |
| Apple App Store | iOS application reviews |
| Reddit | Community discussions |
| YouTube | Video comments |
| GitHub | Issues and discussions |
| Trustpilot | Customer reviews |
| G2 | Software product reviews |
| Capterra | Software reviews |

Availability depends on each platform's API access, permissions, pricing, and terms of service.

## Potential expansion architecture

A future version could introduce a configurable product-source mapping:

```text
              VOC COPILOT
                   |
             Product Selection
                   |
       +-----------+-----------+
       |           |           |
    Copilot      ChatGPT     Gemini
       |           |           |
       +-----------+-----------+
                   |
          Review Source Manager
                   |
       +-----------+-----------+
       |           |           |
    Google       Reddit      YouTube
     Play
       |           |           |
       +-----------+-----------+
                   |
          Shared Ingestion Layer
                   |
        Normalization & Deduplication
                   |
              AI Analysis
                   |
             PostgreSQL
```

This would allow the same intelligence pipeline to analyse different products independently while preserving product and source attribution.

**The current MVP establishes the foundation for this expansion without claiming that every future integration is already implemented.**

---

# Roadmap

## Phase 1 — Reliable Feedback Collection

- [x] Establish frontend deployment.
- [x] Establish backend deployment.
- [x] Configure Supabase PostgreSQL.
- [x] Build an initial ingestion workflow.
- [x] Test Google Play ingestion locally.
- [x] Establish a persistent database.
- [ ] Expand and validate external integrations.
- [ ] Improve incremental ingestion.
- [ ] Introduce reliable automated scheduling.

## Phase 2 — Advanced Feedback Intelligence

- [ ] Improve sentiment analysis.
- [ ] Enhance semantic retrieval.
- [ ] Improve problem clustering.
- [ ] Identify recurring customer complaints.
- [ ] Detect emerging product issues.
- [ ] Improve issue prioritization.
- [ ] Track feedback trends over time.

## Phase 3 — Product Management Intelligence

- [ ] Evidence-backed product recommendations.
- [ ] Feature request identification.
- [ ] Problem frequency and severity analysis.
- [ ] Customer pain-point prioritization.
- [ ] Product improvement opportunity discovery.
- [ ] Historical feedback comparison.

## Phase 4 — Platform Expansion

- [ ] Additional review-source integrations.
- [ ] Multi-product support.
- [ ] Product-specific ingestion configuration.
- [ ] Cross-product comparison.
- [ ] Automated product intelligence reports.
- [ ] Emerging issue notifications.

---

# Contributing

Contributions, suggestions, and improvements are welcome.

To contribute:

1. Fork the repository.
2. Create a feature branch.
3. Implement your changes.
4. Run relevant tests.
5. Submit a pull request with a clear description.

Example:

```bash
git checkout -b feature/new-review-source
```

Please follow the existing project structure and avoid committing API credentials, environment files, or generated data.

---

# Important Notes

- The current MVP focuses on Microsoft Copilot.
- External feedback collection depends on source-specific API access and platform restrictions.
- Some integrations require credentials, approval, or paid access.
- Demo/sample data must not be represented as genuine customer feedback.
- Planned features and integrations are not necessarily available in the current deployment.
- Product insights should be interpreted in the context of available review coverage and data quality.

---

# Final Vision

Customer feedback should not be treated as isolated comments.

It should be treated as a continuous source of product intelligence.

VOC Copilot aims to bridge the gap between what customers say and what product teams decide to build.

By combining customer feedback collection, semantic understanding, problem discovery, and product-oriented analysis, the platform aims to make product decisions more informed and customer-centric.

**Listen better. Understand deeper. Build smarter.**

---

<p align="center">
  <strong>VOC Copilot</strong>
  <br/>
  Turning the Voice of the Customer into the Intelligence Behind Better Products.
</p>
