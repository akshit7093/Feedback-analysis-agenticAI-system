# System Architecture Documentation

## Overview

The Intelligent User Feedback Analysis System is built on a multi-agent architecture using CrewAI. This document provides detailed information about the system design, data flows, and component interactions.

## Core Components

### 1. LLM Provider Abstraction Layer

The system implements a provider-agnostic interface for multiple LLM backends:

```mermaid
graph LR
    A[Application] --> B[LLMProviderFactory]
    B --> C[BaseLLMProvider]
    C --> D[GeminiProvider]
    C --> E[GPTProvider]
    C --> F[OllamaProvider]
    C --> G[LMStudioProvider]
```

**Key Design Principles:**
- **Single Interface**: All providers implement `BaseLLMProvider`
- **Configuration-Driven**: Provider selection via environment variables
- **No Code Changes**: Switch providers without modifying application code
- **Health Monitoring**: Built-in provider health checks

### 2. Agent Architecture

```mermaid
graph TB
    subgraph "Agent Crew"
        A[CSV Reader] --> B[Classifier]
        B --> C{Category}
        C -->|Bug| D[Bug Analyzer]
        C -->|Feature| E[Feature Extractor]
        C -->|Other| F[Ticket Creator]
        D --> F
        E --> F
        F --> G[Quality Critic]
    end
```

**Agent Responsibilities:**

| Agent | Input | Output | LLM Calls |
|-------|-------|--------|-----------|
| CSV Reader | CSV files | Parsed feedback items | 0 |
| Classifier | Feedback text | Category + confidence | 1 per item |
| Bug Analyzer | Bug reports | Technical details | 1 per bug |
| Feature Extractor | Feature requests | Impact analysis | 1 per feature |
| Ticket Creator | Processed data | Structured tickets | 1 per batch |
| Quality Critic | Generated tickets | Review results | 1 per batch |

### 3. Data Flow

```mermaid
sequenceDiagram
    participant Input
    participant Pipeline
    participant Agents
    participant LLM
    participant Output

    Input->>Pipeline: CSV Files
    Pipeline->>Agents: Parse & Queue
    
    loop Processing
        Agents->>LLM: Classification
        LLM-->>Agents: Results
        Agents->>LLM: Analysis
        LLM-->>Agents: Details
    end
    
    Agents->>Output: Tickets CSV
    Agents->>Output: Logs CSV
```

## Processing Pipeline

### Stage 1: Data Ingestion
- Read app_store_reviews.csv
- Read support_emails.csv
- Validate data structure
- Create FeedbackItem objects

### Stage 2: Classification
- Send each item to Classifier Agent
- Get category and confidence score
- Filter out spam (optional)

### Stage 3: Specialized Analysis
- Bug reports → Bug Analysis Agent
- Feature requests → Feature Extractor Agent
- Other categories → Direct to ticket creation

### Stage 4: Ticket Generation
- Combine all analysis results
- Generate structured tickets
- Assign priorities

### Stage 5: Quality Review
- Validate ticket structure
- Check for completeness
- Flag issues for manual review

### Stage 6: Output
- Save tickets to CSV
- Save processing log
- Update metrics

## Error Handling

```mermaid
flowchart TD
    A[Operation] --> B{Success?}
    B -->|Yes| C[Continue]
    B -->|No| D[Log Error]
    D --> E{Retry?}
    E -->|Yes| F[Retry with backoff]
    F --> A
    E -->|No| G[Skip Item]
    G --> H[Continue with next]
    C --> I[Complete]
    H --> I
```

## Scalability Considerations

### Batch Processing
- Process items in configurable batches (default: 5)
- Reduces memory usage
- Allows progress tracking

### Parallel Execution
- CrewAI supports parallel agent execution
- Future enhancement: Process batches in parallel

### Caching
- Option to cache LLM responses
- Redis integration for distributed caching

## Security

### API Key Management
- Keys stored in environment variables
- Never logged or exposed
- Support for key rotation

### Data Privacy
- Local LLM options (Ollama, LM Studio)
- No data sent to cloud providers when using local LLMs
- PII detection and masking (future enhancement)

## Monitoring

### Metrics Collected
- Processing time per item
- LLM API call count
- Token usage
- Error rates
- Classification accuracy (vs expected)

### Health Checks
- Provider connectivity
- Disk space
- Memory usage
- Processing queue depth
