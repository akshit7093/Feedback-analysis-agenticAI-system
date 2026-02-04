# System Diagrams

This document contains all Mermaid diagrams for the Feedback Analysis System.

## Table of Contents

1. [System Architecture](#1-system-architecture)
2. [Data Flow](#2-data-flow)
3. [User Journey](#3-user-journey)
4. [Agent Workflow](#4-agent-workflow)
5. [Component Interaction](#5-component-interaction)
6. [State Machine](#6-state-machine)
7. [Entity Relationship](#7-entity-relationship)
8. [Deployment Architecture](#8-deployment-architecture)

---

## 1. System Architecture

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

## 2. Data Flow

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

---

## 3. User Journey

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

---

## 4. Agent Workflow

### 4.1 Sequence Diagram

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

### 4.2 Agent Collaboration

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

---

## 5. Component Interaction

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

---

## 6. State Machine

### 6.1 Ticket Lifecycle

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

### 6.2 Processing State Machine

```mermaid
stateDiagram-v2
    [*] --> Idle: System Start
    Idle --> Loading: Load CSV Files
    
    Loading --> Validating: Validate Data
    Loading --> Error: Parse Error
    
    Validating --> Classifying: Data Valid
    Validating --> Error: Validation Failed
    
    Classifying --> Analyzing: Classification Complete
    Classifying --> Error: Classification Error
    
    Analyzing --> CreatingTickets: Analysis Complete
    Analyzing --> Error: Analysis Error
    
    CreatingTickets --> Reviewing: Tickets Created
    CreatingTickets --> Error: Creation Error
    
    Reviewing --> Saving: Review Complete
    Reviewing --> Error: Review Error
    
    Saving --> Complete: Save Success
    Saving --> Error: Save Failed
    
    Error --> Idle: Reset
    Complete --> Idle: Process More
    Complete --> [*]: Shutdown
```

---

## 7. Entity Relationship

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

---

## 8. Deployment Architecture

### 8.1 Docker Compose Stack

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

### 8.2 Provider Selection Flow

```mermaid
flowchart TD
    A[Start] --> B{Select Provider}
    B -->|Gemini| C[Set GEMINI_API_KEY]
    B -->|GPT| D[Set OPENAI_API_KEY]
    B -->|Ollama| E[Set OLLAMA_BASE_URL]
    B -->|LM Studio| F[Set LM_STUDIO_BASE_URL]
    
    C --> G[Initialize Provider]
    D --> G
    E --> G
    F --> G
    
    G --> H{Health Check}
    H -->|Pass| I[Provider Ready]
    H -->|Fail| J[Log Error]
    J --> K{Retry?}
    K -->|Yes| G
    K -->|No| L[Use Fallback]
    
    I --> M[Process Feedback]
    L --> M
```

---

## Class Diagrams

### LLM Provider Class Hierarchy

```mermaid
classDiagram
    class BaseLLMProvider {
        <<abstract>>
        +config: LLMConfig
        +generate(prompt, system_prompt) LLMResponse
        +generate_stream(prompt, system_prompt) Generator
        +chat(messages) LLMResponse
        +health_check() bool
        #_validate_config()
    }
    
    class GeminiProvider {
        +generate(prompt) LLMResponse
        +chat(messages) LLMResponse
        +generate_stream(prompt) Generator
    }
    
    class GPTProvider {
        +generate(prompt) LLMResponse
        +chat(messages) LLMResponse
        +generate_stream(prompt) Generator
    }
    
    class OllamaProvider {
        +generate(prompt) LLMResponse
        +chat(messages) LLMResponse
        +generate_stream(prompt) Generator
    }
    
    class LMStudioProvider {
        +generate(prompt) LLMResponse
        +chat(messages) LLMResponse
        +generate_stream(prompt) Generator
    }
    
    class LLMProviderFactory {
        +create_provider(config) BaseLLMProvider$
        +create_from_env() BaseLLMProvider$
        +get_available_providers() List$
    }
    
    class LLMConfig {
        +provider: ProviderType
        +api_key: str
        +base_url: str
        +model: str
        +temperature: float
        +max_tokens: int
        +timeout: int
    }
    
    class LLMResponse {
        +content: str
        +model: str
        +usage: dict
        +raw_response: any
        +success: bool
        +error_message: str
    }
    
    BaseLLMProvider <|-- GeminiProvider
    BaseLLMProvider <|-- GPTProvider
    BaseLLMProvider <|-- OllamaProvider
    BaseLLMProvider <|-- LMStudioProvider
    LLMProviderFactory ..> BaseLLMProvider : creates
    LLMConfig ..> BaseLLMProvider : configures
    LLMResponse <-- BaseLLMProvider : returns
```

### Agent Class Hierarchy

```mermaid
classDiagram
    class FeedbackAnalysisCrew {
        +llm: BaseLLMProvider
        +feedback_items: List
        +tickets: List
        +processing_log: List
        +csv_reader_agent: Agent
        +classifier_agent: Agent
        +bug_analyzer_agent: Agent
        +feature_extractor_agent: Agent
        +ticket_creator_agent: Agent
        +quality_critic_agent: Agent
        +process_feedback(reviews, emails, output) dict
        +get_statistics() dict
        -_create_agents()
        -_create_processing_crew(batch)
        -_parse_tickets_from_result(result, batch)
        -_save_tickets(path)
        -_save_processing_log(path)
    }
    
    class FeedbackItem {
        +source_id: str
        +source_type: str
        +content: str
        +metadata: dict
        +category: str
        +priority: str
        +technical_details: str
        +ticket_title: str
        +confidence_score: float
    }
    
    class Ticket {
        +ticket_id: str
        +source_id: str
        +source_type: str
        +title: str
        +description: str
        +category: str
        +priority: str
        +technical_details: str
        +created_at: str
        +status: str
        +reviewed: bool
        +review_notes: str
    }
    
    class Agent {
        +role: str
        +goal: str
        +backstory: str
        +verbose: bool
        +allow_delegation: bool
        +tools: List
        +llm: any
        +execute_task(task)
    }
    
    class Task {
        +description: str
        +expected_output: str
        +agent: Agent
        +execute()
    }
    
    class Crew {
        +agents: List
        +tasks: List
        +process: Process
        +kickoff()
    }
    
    FeedbackAnalysisCrew --> FeedbackItem : processes
    FeedbackAnalysisCrew --> Ticket : generates
    FeedbackAnalysisCrew --> Agent : creates
    FeedbackAnalysisCrew --> Crew : orchestrates
    Agent --> Task : executes
    Crew --> Agent : manages
    Crew --> Task : schedules
```

---

## Gantt Chart - Project Timeline

```mermaid
gantt
    title Project Development Timeline
    dateFormat  YYYY-MM-DD
    section Phase 1
    Requirements Analysis    :done, req, 2024-01-01, 3d
    Architecture Design      :done, arch, after req, 3d
    section Phase 2
    LLM Provider Module      :done, llm, after arch, 4d
    Agent Implementation     :done, agents, after llm, 5d
    Data Pipeline            :done, pipeline, after agents, 3d
    section Phase 3
    Streamlit UI             :done, ui, after pipeline, 4d
    Testing & QA             :done, test, after ui, 3d
    section Phase 4
    Docker Setup             :done, docker, after test, 2d
    Documentation            :done, docs, after docker, 3d
    Deployment               :deploy, after docs, 2d
```
