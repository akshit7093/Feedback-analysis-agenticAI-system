# 🤖 Intelligent User Feedback Analysis System

> A multi-agent AI system powered by **CrewAI** that automatically analyzes user feedback from multiple sources, classifies content, extracts insights, and generates structured tickets.

[![Python 3.9](https://img.shields.io/badge/python-3.9-blue.svg)](https://www.python.org/downloads/)
[![CrewAI](https://img.shields.io/badge/powered%20by-CrewAI-green.svg)](https://crewai.io)
[![Streamlit](https://img.shields.io/badge/UI-Streamlit-ff4b4b.svg)](https://streamlit.io)
[![Docker](https://img.shields.io/badge/docker-ready-blue.svg)](https://www.docker.com)

---

## 📋 Table of Contents

- [Features](#-features)
- [Architecture](#-architecture)
- [Quick Start](#-quick-start)
- [Installation](#-installation)
- [Usage](#-usage)
- [LLM Providers](#-llm-providers)
- [Docker Deployment](#-docker-deployment)
- [Mermaid Diagrams](#-mermaid-diagrams)
- [API Reference](#-api-reference)
- [Contributing](#-contributing)

---

## ✨ Features

### Core Capabilities
- **📖 Multi-Source Ingestion**: Process app store reviews and support emails from CSV files
- **🏷️ Intelligent Classification**: Categorize feedback as Bug, Feature Request, Praise, Complaint, or Spam
- **🐛 Bug Analysis**: Extract technical details, reproduction steps, and severity assessments
- **✨ Feature Extraction**: Identify feature requests and estimate user impact
- **🎫 Automated Ticketing**: Generate structured tickets with proper formatting
- **✅ Quality Assurance**: Automated review for completeness and accuracy

### Multi-Agent Architecture
| Agent | Responsibility |
|-------|---------------|
| **CSV Reader Agent** | Reads and parses feedback data from CSV files |
| **Feedback Classifier Agent** | Categorizes feedback using NLP with confidence scores |
| **Bug Analysis Agent** | Extracts technical details and severity assessments |
| **Feature Extractor Agent** | Identifies features and estimates user impact |
| **Ticket Creator Agent** | Generates structured tickets and logs to CSV |
| **Quality Critic Agent** | Reviews tickets for completeness and accuracy |

### LLM Provider Support
- ☁️ **Google Gemini** (API)
- ☁️ **OpenAI GPT** (API)
- 🖥️ **Ollama** (Local)
- 🖥️ **LM Studio** (Local)

---

## 🏗️ Architecture

### High-Level System Architecture

```mermaid
graph TB
    subgraph "Input Layer"
        A1[App Store Reviews CSV]
        A2[Support Emails CSV]
    end

    subgraph "Processing Layer<br/>CrewAI Multi-Agent System"
        B1[CSV Reader Agent]
        B2[Feedback Classifier Agent]
        B3[Bug Analysis Agent]
        B4[Feature Extractor Agent]
        B5[Ticket Creator Agent]
        B6[Quality Critic Agent]
    end

    subgraph "LLM Provider Layer"
        C1[Google Gemini]
        C2[OpenAI GPT]
        C3[Ollama Local]
        C4[LM Studio Local]
    end

    subgraph "Output Layer"
        D1[Generated Tickets CSV]
        D2[Processing Log CSV]
        D3[Metrics & Analytics]
    end

    subgraph "User Interface"
        E1[Streamlit Dashboard]
        E2[Configuration Panel]
        E3[Manual Override]
    end

    A1 --> B1
    A2 --> B1
    B1 --> B2
    B2 --> B3
    B2 --> B4
    B3 --> B5
    B4 --> B5
    B5 --> B6
    B6 --> D1
    B6 --> D2
    
    B2 -.-> C1
    B2 -.-> C2
    B2 -.-> C3
    B2 -.-> C4
    
    D1 --> E1
    D2 --> E1
    D3 --> E1
    E1 --> E2
    E2 --> E3
    E3 -.-> B5
```

---

## 🚀 Quick Start

### Using Docker (Recommended)

```bash
# Clone the repository
git clone <repository-url>
cd feedback-analysis-system

# Copy environment file
cp .env.example .env

# Start with Docker Compose
docker-compose up -d

# Access the UI at http://localhost:8501
```

### Using Python

```bash
# Install dependencies
pip install -r requirements.txt

# Set environment variables
export LLM_PROVIDER=ollama
export LLM_MODEL=llama3.2

# Run the demo
python src/main.py demo

# Launch the UI
python src/main.py ui
```

---

## 📦 Installation

### Prerequisites
- Python 3.9+
- Docker & Docker Compose (optional)
- For local LLMs: Ollama or LM Studio

### Step-by-Step Installation

1. **Clone the repository**
```bash
git clone <repository-url>
cd feedback-analysis-system
```

2. **Create virtual environment**
```bash
python3.9 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Configure environment**
```bash
cp .env.example .env
# Edit .env with your API keys and preferences
```

5. **Verify installation**
```bash
python src/main.py test-provider
```

---

## 💻 Usage

### Command Line Interface

```bash
# Process feedback files
python src/main.py process \
    --reviews data/input/app_store_reviews.csv \
    --emails data/input/support_emails.csv \
    --output data/output

# Launch Streamlit UI
python src/main.py ui --port 8501

# Validate generated tickets
python src/main.py validate --tickets data/output/generated_tickets.csv

# Test LLM provider
python src/main.py test-provider --provider ollama

# Run demo with sample data
python src/main.py demo
```

### Web Interface

The Streamlit UI provides:
- **📊 Dashboard**: Overview of processed feedback and tickets
- **🔄 Process**: Run the analysis pipeline
- **🎫 Tickets**: Manage and edit generated tickets
- **📈 Analytics**: View statistics and visualizations
- **📁 Data**: Browse input and output data

---

## 🔌 LLM Providers

### Configuration

The system uses a unified provider interface. Set your provider in `.env`:

```bash
# For Google Gemini
LLM_PROVIDER=gemini
GEMINI_API_KEY=your_key_here

# For OpenAI GPT
LLM_PROVIDER=gpt
OPENAI_API_KEY=your_key_here

# For Ollama (local)
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434

# For LM Studio (local)
LLM_PROVIDER=lm_studio
LM_STUDIO_BASE_URL=http://localhost:1234/v1
```

### Provider Abstraction Layer

```mermaid
classDiagram
    class BaseLLMProvider {
        <<abstract>>
        +config: LLMConfig
        +generate(prompt, system_prompt) LLMResponse
        +generate_stream(prompt, system_prompt) Generator
        +chat(messages) LLMResponse
        +health_check() bool
    }
    
    class GeminiProvider {
        +generate(prompt) LLMResponse
        +chat(messages) LLMResponse
    }
    
    class GPTProvider {
        +generate(prompt) LLMResponse
        +chat(messages) LLMResponse
    }
    
    class OllamaProvider {
        +generate(prompt) LLMResponse
        +chat(messages) LLMResponse
    }
    
    class LMStudioProvider {
        +generate(prompt) LLMResponse
        +chat(messages) LLMResponse
    }
    
    class LLMProviderFactory {
        +create_provider(config) BaseLLMProvider
        +create_from_env() BaseLLMProvider
    }
    
    BaseLLMProvider <|-- GeminiProvider
    BaseLLMProvider <|-- GPTProvider
    BaseLLMProvider <|-- OllamaProvider
    BaseLLMProvider <|-- LMStudioProvider
    LLMProviderFactory ..> BaseLLMProvider : creates
```

---

## 🐳 Docker Deployment

### Basic Deployment

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f feedback-analysis

# Stop services
docker-compose down
```

### With Ollama (Local LLM)

```bash
# Start with Ollama service
docker-compose up -d ollama feedback-analysis

# Pull a model
docker exec feedback-analysis-ollama ollama pull llama3.2
```

### With Monitoring (Prometheus + Grafana)

```bash
# Start with monitoring stack
docker-compose --profile monitoring up -d

# Access Grafana at http://localhost:3000
# Default credentials: admin/admin
```

### Production Deployment

```bash
# Build production image
docker build -t feedback-analysis:latest .

# Run with custom environment
docker run -d \
    -p 8501:8501 \
    -e LLM_PROVIDER=gpt \
    -e OPENAI_API_KEY=$OPENAI_API_KEY \
    -v $(pwd)/data:/app/data \
    feedback-analysis:latest
```

---

## 📊 Mermaid Diagrams

### 1. User Journey

```mermaid
journey
    title User Journey - Feedback Analysis System
    section Data Input
      Upload CSV files: 5: User
      Configure settings: 4: User
    section Processing
      Start analysis: 5: User, System
      Agent collaboration: 5: System
      Generate tickets: 5: System
    section Review
      View dashboard: 4: User
      Review tickets: 4: User
      Edit/Approve tickets: 3: User
    section Export
      Download results: 5: User
      View analytics: 4: User
```

### 2. Data Flow Diagram

```mermaid
flowchart TD
    A[User Uploads CSV Files] --> B[CSV Reader Agent]
    B --> C{Parse Success?}
    C -->|No| D[Log Error]
    C -->|Yes| E[Feedback Items Queue]
    
    E --> F[Feedback Classifier Agent]
    F --> G[Classified Items]
    
    G --> H{Category?}
    H -->|Bug| I[Bug Analysis Agent]
    H -->|Feature| J[Feature Extractor Agent]
    H -->|Praise/Complaint/Spam| K[Direct to Ticket Creator]
    
    I --> L[Technical Details]
    J --> M[Impact Assessment]
    K --> N[Ticket Creator Agent]
    L --> N
    M --> N
    
    N --> O[Generated Tickets]
    O --> P[Quality Critic Agent]
    
    P --> Q{Quality Check}
    Q -->|Pass| R[Save to CSV]
    Q -->|Fail| S[Flag for Review]
    
    R --> T[Output Files]
    S --> T
    
    T --> U[Streamlit Dashboard]
    U --> V[User Review]
```

### 3. Agent Workflow Sequence

```mermaid
sequenceDiagram
    autonumber
    participant User
    participant UI as Streamlit UI
    participant CRA as CSV Reader Agent
    participant FCA as Feedback Classifier
    participant BAA as Bug Analysis Agent
    participant FEA as Feature Extractor
    participant TCA as Ticket Creator
    participant QCA as Quality Critic
    participant LLM as LLM Provider
    participant CSV as Output CSV

    User->>UI: Upload CSV files
    UI->>CRA: Read feedback data
    CRA->>CSV: Load CSV files
    CSV-->>CRA: Raw data
    CRA-->>UI: Feedback items
    
    UI->>FCA: Classify items
    loop For each item
        FCA->>LLM: Classification prompt
        LLM-->>FCA: Category + confidence
    end
    FCA-->>UI: Classified items
    
    par Bug Analysis
        UI->>BAA: Analyze bugs
        BAA->>LLM: Extraction prompt
        LLM-->>BAA: Technical details
        BAA-->>UI: Bug analysis
    and Feature Extraction
        UI->>FEA: Extract features
        FEA->>LLM: Feature prompt
        LLM-->>FEA: Feature details
        FEA-->>UI: Feature analysis
    end
    
    UI->>TCA: Create tickets
    TCA->>LLM: Ticket generation
    LLM-->>TCA: Structured tickets
    TCA-->>UI: Generated tickets
    
    UI->>QCA: Review quality
    QCA->>QCA: Validate structure
    QCA-->>UI: Review results
    
    UI->>CSV: Save tickets
    UI-->>User: Display results
```

### 4. Agent Collaboration Flow

```mermaid
graph LR
    subgraph "CrewAI Orchestration"
        A[CSV Reader] -->|Raw Data| B[Classifier]
        B -->|Bugs| C[Bug Analyzer]
        B -->|Features| D[Feature Extractor]
        B -->|Other| E[Ticket Creator]
        C -->|Technical Details| E
        D -->|Impact Analysis| E
        E -->|Draft Tickets| F[Quality Critic]
        F -->|Reviewed| G[Final Output]
    end
    
    style A fill:#e1f5fe
    style B fill:#fff3e0
    style C fill:#ffebee
    style D fill:#e8f5e9
    style E fill:#f3e5f5
    style F fill:#fff8e1
    style G fill:#e0f2f1
```

### 5. Component Interaction

```mermaid
graph TB
    subgraph "Frontend"
        UI[Streamlit UI]
    end
    
    subgraph "Backend Core"
        MAIN[main.py CLI]
        AGENTS[feedback_agents.py]
        PROVIDER[llm_provider.py]
        UTILS[helpers.py]
    end
    
    subgraph "External Services"
        GEMINI[Google Gemini API]
        GPT[OpenAI API]
        OLLAMA[Ollama Local]
        LMSTUDIO[LM Studio Local]
    end
    
    subgraph "Data Storage"
        INPUT[(Input CSV)]
        OUTPUT[(Output CSV)]
        LOGS[(Processing Logs)]
    end
    
    UI --> MAIN
    MAIN --> AGENTS
    AGENTS --> PROVIDER
    AGENTS --> UTILS
    PROVIDER --> GEMINI
    PROVIDER --> GPT
    PROVIDER --> OLLAMA
    PROVIDER --> LMSTUDIO
    MAIN --> INPUT
    AGENTS --> OUTPUT
    AGENTS --> LOGS
    UI --> OUTPUT
```

### 6. State Machine - Ticket Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Draft: Create Ticket
    Draft --> UnderReview: Submit for Review
    
    UnderReview --> Approved: Quality Check Pass
    UnderReview --> Rejected: Quality Check Fail
    UnderReview --> NeedsEdit: Manual Review
    
    NeedsEdit --> Draft: Edit
    NeedsEdit --> Approved: Approve
    
    Rejected --> Draft: Revise
    Rejected --> Closed: Discard
    
    Approved --> InProgress: Start Work
    InProgress --> Resolved: Complete
    InProgress --> Blocked: Blocked
    
    Blocked --> InProgress: Unblock
    Blocked --> Closed: Cancel
    
    Resolved --> Closed: Verify
    Closed --> [*]
```

### 7. ERD - Data Model

```mermaid
erDiagram
    FEEDBACK_ITEM {
        string source_id PK
        string source_type
        string content
        json metadata
        string category
        string priority
        string technical_details
        float confidence_score
    }
    
    TICKET {
        string ticket_id PK
        string source_id FK
        string source_type
        string title
        string description
        string category
        string priority
        string technical_details
        datetime created_at
        string status
        boolean reviewed
        string review_notes
    }
    
    PROCESSING_LOG {
        string log_id PK
        datetime timestamp
        string event
        string source_id FK
        string agent
        string action
        json details
    }
    
    FEEDBACK_ITEM ||--o{ TICKET : generates
    FEEDBACK_ITEM ||--o{ PROCESSING_LOG : logs
    TICKET ||--o{ PROCESSING_LOG : logs
```

### 8. Deployment Architecture

```mermaid
graph TB
    subgraph "Docker Host"
        subgraph "feedback-analysis Network"
            APP[Feedback Analysis App<br/>Port: 8501]
            OLLAMA[Ollama Service<br/>Port: 11434]
            
            subgraph "Optional Monitoring"
                PROM[Prometheus<br/>Port: 9090]
                GRAF[Grafana<br/>Port: 3000]
            end
        end
        
        subgraph "Volumes"
            VOL1[ollama-data]
            VOL2[data/output]
            VOL3[data/logs]
        end
    end
    
    USER[User Browser] -->|HTTP| APP
    APP -->|API| OLLAMA
    APP -->|Metrics| PROM
    GRAF -->|Query| PROM
    
    OLLAMA --> VOL1
    APP --> VOL2
    APP --> VOL3
    
    subgraph "External APIs"
        GEMINI[Google Gemini]
        OPENAI[OpenAI]
    end
    
    APP -.->|Optional| GEMINI
    APP -.->|Optional| OPENAI
```

---

## 📚 API Reference

### LLM Provider API

```python
from src.providers.llm_provider import get_llm, LLMConfig, ProviderType

# Get LLM instance
llm = get_llm(provider="ollama", model="llama3.2")

# Generate text
response = llm.generate(
    prompt="What is the capital of France?",
    system_prompt="You are a helpful assistant."
)

print(response.content)  # "Paris"
print(response.usage)    # Token usage stats
```

### Feedback Analysis Crew

```python
from src.agents.feedback_agents import FeedbackAnalysisCrew

# Initialize crew
crew = FeedbackAnalysisCrew()

# Process feedback
results = crew.process_feedback(
    app_reviews_path="data/input/app_store_reviews.csv",
    support_emails_path="data/input/support_emails.csv",
    output_dir="data/output"
)

# Get statistics
stats = crew.get_statistics()
print(f"Total tickets: {stats['total_tickets']}")
```

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

---

## 🙏 Acknowledgments

- [CrewAI](https://crewai.io) - Multi-agent framework
- [Streamlit](https://streamlit.io) - Web UI framework
- [Ollama](https://ollama.ai) - Local LLM runner

---

<div align="center">
  <p><strong>Built with ❤️ using CrewAI & Streamlit</strong></p>
  <p>Multi-Provider LLM Support: Gemini | GPT | Ollama | LM Studio</p>
</div>
