"""
Feedback Analysis Multi-Agent System
====================================
CrewAI-based multi-agent system for intelligent user feedback analysis.

Agents:
1. CSV Reader Agent - Reads and parses feedback data from CSV files
2. Feedback Classifier Agent - Categorizes feedback (bug, feature, praise, complaint, spam)
3. Bug Analysis Agent - Extracts technical details from bug reports
4. Feature Extractor Agent - Identifies feature requests and estimates impact
5. Ticket Creator Agent - Generates structured tickets
6. Quality Critic Agent - Reviews tickets for completeness and accuracy
"""

import os
import json
import logging
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime
import pandas as pd

from crewai import Agent, Task, Crew, Process
from crewai.tools import BaseTool

import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from providers.llm_provider import get_llm, BaseLLMProvider

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class FeedbackItem:
    """Represents a single feedback item."""
    source_id: str
    source_type: str  # 'app_review' or 'support_email'
    content: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    category: Optional[str] = None
    priority: Optional[str] = None
    technical_details: Optional[str] = None
    ticket_title: Optional[str] = None
    ticket_description: Optional[str] = None
    confidence_score: float = 0.0


@dataclass
class Ticket:
    """Represents a generated ticket."""
    ticket_id: str
    source_id: str
    source_type: str
    title: str
    description: str
    category: str
    priority: str
    technical_details: str
    created_at: str
    status: str = "open"
    reviewed: bool = False
    review_notes: str = ""


# ============== Custom Tools ==============

class CSVReaderTool(BaseTool):
    """Tool for reading CSV files."""
    name: str = "csv_reader"
    description: str = """Reads CSV files and returns data as JSON.
    Call with: csv_reader(file_path='path/to/file.csv')
    Returns JSON with columns, row_count, and data array."""
    
    def _run(self, file_path: str) -> str:
        """Read CSV file and return content as JSON string."""
        try:
            df = pd.read_csv(file_path)
            records = df.to_dict('records')
            return json.dumps({
                "success": True,
                "columns": list(df.columns),
                "row_count": len(records),
                "data": records
            })
        except Exception as e:
            return json.dumps({"success": False, "error": str(e)})


class TicketWriterTool(BaseTool):
    """Tool for writing tickets to CSV."""
    name: str = "ticket_writer"
    description: str = """Writes tickets to CSV file. 
    Call with: ticket_writer(tickets_json='[{"ticket_id": "TKT-001", "title": "...", "description": "...", "category": "...", "priority": "..."}]')
    Returns JSON with success status and count of tickets written."""
    
    def _run(self, tickets_json: str) -> str:
        """Write tickets to CSV file at data/output/generated_tickets.csv."""
        try:
            output_path = os.path.join(os.getcwd(), "data", "output", "generated_tickets.csv")
            
            tickets = json.loads(tickets_json)
            if not isinstance(tickets, list):
                tickets = [tickets]
            
            df = pd.DataFrame(tickets)
            
            # Ensure output directory exists
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            # Append if file exists
            if os.path.exists(output_path):
                existing_df = pd.read_csv(output_path)
                df = pd.concat([existing_df, df], ignore_index=True)
            
            df.to_csv(output_path, index=False)
            return json.dumps({
                "success": True,
                "tickets_written": len(tickets),
                "output_file": output_path
            })
        except Exception as e:
            return json.dumps({"success": False, "error": str(e)})


class DataValidatorTool(BaseTool):
    """Tool for validating ticket data quality."""
    name: str = "data_validator"
    description: str = """Validates ticket data structure. 
    Call with: data_validator(data_json='[{"title": "...", "description": "...", "category": "...", "priority": "..."}]')
    Returns JSON with success status and any issues found."""
    
    def _run(self, data_json: str) -> str:
        """Validate ticket data - auto-detects format based on fields present."""
        try:
            data = json.loads(data_json)
            if not isinstance(data, list):
                data = [data]
            
            issues = []
            
            # Auto-detect type: if has "title", it's a ticket; if has "content", it's feedback
            sample = data[0] if data else {}
            
            if "title" in sample or "ticket_id" in sample:
                # Ticket validation
                required_fields = ["title", "description", "category", "priority"]
                for idx, item in enumerate(data):
                    for field in required_fields:
                        if field not in item or not item[field]:
                            issues.append(f"Missing {field} in ticket {idx + 1}")
            else:
                # Feedback validation  
                required_fields = ["source_id", "content"]
                for item in data:
                    for field in required_fields:
                        if field not in item or not item[field]:
                            issues.append(f"Missing {field} in item {item.get('source_id', 'unknown')}")
            
            return json.dumps({
                "success": len(issues) == 0,
                "issues": issues,
                "issue_count": len(issues),
                "validated_count": len(data)
            })
        except Exception as e:
            return json.dumps({"success": False, "error": str(e)})


# ============== Agent Factory ==============

class FeedbackAnalysisCrew:
    """Main class for the feedback analysis multi-agent system."""

    def __init__(self, llm_provider: Optional[BaseLLMProvider] = None):
        """Initialize the crew with an LLM provider."""
        self.llm = llm_provider or get_llm()
        self.feedback_items: List[FeedbackItem] = []
        self.tickets: List[Ticket] = []
        self.processing_log: List[Dict] = []
        
        # Initialize tools
        self.csv_reader_tool = CSVReaderTool()
        self.ticket_writer_tool = TicketWriterTool()
        self.validator_tool = DataValidatorTool()
        
        # Create agents
        self._create_agents()
    
    def _create_agents(self) -> None:
        """Create all agents for the crew."""
        
        # 1. CSV Reader Agent
        self.csv_reader_agent = Agent(
            role="CSV Data Reader",
            goal="Read and parse CSV files containing user feedback data accurately",
            backstory="""You are a data ingestion specialist with expertise in parsing 
            various CSV formats. You carefully read feedback data from app store reviews 
            and support emails, ensuring all fields are correctly extracted and formatted.""",
            verbose=True,
            allow_delegation=False,
            tools=[self.csv_reader_tool],
            llm=self._get_crew_llm()
        )
        
        # 2. Feedback Classifier Agent
        self.classifier_agent = Agent(
            role="Feedback Classifier",
            goal="Categorize feedback into Bug, Feature Request, Praise, Complaint, or Spam",
            backstory="""You are an expert NLP specialist trained in sentiment analysis 
            and content classification. You analyze user feedback and accurately categorize 
            it into one of five categories: Bug, Feature Request, Praise, Complaint, or Spam. 
            You provide confidence scores for your classifications.""",
            verbose=True,
            allow_delegation=False,
            llm=self._get_crew_llm()
        )
        
        # 3. Bug Analysis Agent
        self.bug_analyzer_agent = Agent(
            role="Bug Analysis Specialist",
            goal="Extract technical details from bug reports including reproduction steps and severity",
            backstory="""You are a senior QA engineer with deep technical expertise. 
            You analyze bug reports to extract: device information, OS versions, app versions, 
            steps to reproduce, expected vs actual behavior, and severity assessment. 
            You create detailed technical summaries that help developers fix issues quickly.""",
            verbose=True,
            allow_delegation=False,
            llm=self._get_crew_llm()
        )
        
        # 4. Feature Extractor Agent
        self.feature_extractor_agent = Agent(
            role="Feature Request Analyst",
            goal="Identify feature requests and estimate user impact and demand",
            backstory="""You are a product analyst specializing in feature request analysis. 
            You identify feature requests from user feedback, extract the core need, 
            estimate user impact based on frequency and user type, and assess implementation 
            complexity. You help product teams prioritize the roadmap.""",
            verbose=True,
            allow_delegation=False,
            llm=self._get_crew_llm()
        )
        
        # 5. Ticket Creator Agent
        self.ticket_creator_agent = Agent(
            role="Ticket Creation Specialist",
            goal="Generate well-structured tickets with proper formatting and priority assignment",
            backstory="""You are a project management expert who creates clear, actionable tickets. 
            You format tickets with appropriate titles, detailed descriptions, correct categories, 
            and accurate priority levels. You ensure tickets follow best practices for issue tracking.
            Return your output as a properly formatted JSON array.""",
            verbose=True,
            allow_delegation=False,
            tools=[self.ticket_writer_tool],
            llm=self._get_crew_llm()
        )
        
        # 6. Quality Critic Agent
        self.quality_critic_agent = Agent(
            role="Quality Assurance Critic",
            goal="Review generated tickets for completeness, accuracy, and consistency",
            backstory="""You are a meticulous quality assurance specialist. You review 
            generated tickets to ensure they are complete, accurate, and consistent. 
            You check for missing information, incorrect classifications, and formatting issues. 
            You provide constructive feedback for improvement.""",
            verbose=True,
            allow_delegation=False,
            tools=[self.validator_tool],
            llm=self._get_crew_llm()
        )
    
    def _get_crew_llm(self):
        """Get LLM configuration for CrewAI v1.9.x using native LLM class."""
        from crewai import LLM
        
        provider_type = os.getenv("LLM_PROVIDER", "ollama")
        model_name = os.getenv("LLM_MODEL", "llama3.2")
        temperature = float(os.getenv("LLM_TEMPERATURE", "0.7"))
        
        logger.info(f"Configuring LLM: Provider={provider_type}, Model={model_name}, Temp={temperature}")
        
        if provider_type == "gpt":
            # OpenAI GPT models use "openai/" prefix
            return LLM(
                model=f"openai/{model_name}",
                temperature=temperature,
                api_key=os.getenv("OPENAI_API_KEY")
            )
        elif provider_type == "gemini":
            # Google Gemini models use "gemini/" prefix
            return LLM(
                model=f"gemini/{model_name}",
                temperature=temperature,
                api_key=os.getenv("GEMINI_API_KEY")
            )
        elif provider_type == "lm_studio":
            # LM Studio uses OpenAI-compatible API with "openai/" prefix
            return LLM(
                model=f"openai/{model_name}",
                temperature=temperature,
                base_url=os.getenv("LM_STUDIO_BASE_URL", "http://localhost:1234/v1"),
                api_key="not-needed"
            )
        else:  # ollama default
            # Ollama models use "ollama/" prefix
            return LLM(
                model=f"ollama/{model_name}",
                temperature=temperature,
                base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
            )
    
    def read_csv_task(self, file_path: str, source_type: str) -> Task:
        """Create a task to read CSV file."""
        return Task(
            description=f"""Read the CSV file at {file_path} containing {source_type} data.
            Extract all rows and return them in a structured format with all columns.
            Ensure data integrity and handle any parsing errors gracefully.""",
            expected_output="""A JSON object containing:
            - columns: list of column names
            - row_count: number of rows
            - data: list of all records as dictionaries""",
            agent=self.csv_reader_agent
        )
    
    def classify_feedback_task(self, feedback_data: str) -> Task:
        """Create a task to classify feedback."""
        return Task(
            description=f"""Classify each feedback item in the following data:
            {feedback_data}
            
            For each item, determine:
            1. Category: Bug, Feature Request, Praise, Complaint, or Spam
            2. Confidence score (0-1)
            3. Brief reasoning for classification
            
            Categories:
            - Bug: Something is broken or not working
            - Feature Request: User wants new functionality
            - Praise: Positive feedback
            - Complaint: Negative feedback about non-technical issues
            - Spam: Irrelevant or promotional content""",
            expected_output="""A JSON list where each item contains:
            - source_id: original ID
            - category: assigned category
            - confidence: confidence score
            - reasoning: brief explanation""",
            agent=self.classifier_agent
        )
    
    def analyze_bug_task(self, bug_feedback: str) -> Task:
        """Create a task to analyze bug reports."""
        return Task(
            description=f"""Analyze the following bug reports and extract technical details:
            {bug_feedback}
            
            For each bug, extract:
            1. Device/OS information
            2. App version
            3. Steps to reproduce
            4. Expected vs actual behavior
            5. Severity: Critical, High, Medium, or Low
            6. Technical summary for developers""",
            expected_output="""A JSON list where each item contains:
            - source_id: original ID
            - device_info: device and OS details
            - app_version: version string
            - reproduction_steps: step-by-step guide
            - severity: severity level
            - technical_summary: detailed technical description""",
            agent=self.bug_analyzer_agent
        )
    
    def extract_feature_task(self, feature_feedback: str) -> Task:
        """Create a task to extract feature requests."""
        return Task(
            description=f"""Analyze the following feature requests:
            {feature_feedback}
            
            For each request, extract:
            1. Core feature description
            2. User benefit/value proposition
            3. Estimated user impact (High/Medium/Low)
            4. Implementation complexity estimate
            5. Similar existing features (if any)""",
            expected_output="""A JSON list where each item contains:
            - source_id: original ID
            - feature_description: clear description
            - user_benefit: value to users
            - impact: estimated impact level
            - complexity: implementation complexity""",
            agent=self.feature_extractor_agent
        )
    
    def create_ticket_task(self, feedback_data: str, classification_context: str = None) -> Task:
        """Create a task to generate tickets from feedback with context from classification."""
        context_section = ""
        if classification_context:
            context_section = f"""
            Use this classification context to inform ticket creation:
            {classification_context}
            """
        
        return Task(
            description=f"""Generate structured support tickets from the following user feedback:
            
            FEEDBACK DATA:
            {feedback_data}
            {context_section}
            
            INSTRUCTIONS:
            For EACH feedback item in the data above, create ONE ticket with these fields:
            1. ticket_id: Generate unique ID like "TKT-001", "TKT-002", etc.
            2. source_id: Copy the original source_id from the feedback
            3. source_type: Copy the source_type (app_review or support_email)
            4. title: Create clear, actionable title (50-100 chars) summarizing the issue
            5. description: Write detailed description including context and impact
            6. category: One of: Bug, Feature Request, Praise, Complaint, Spam
            7. priority: One of: Critical, High, Medium, Low (based on severity/impact)
            8. technical_details: Include device info, steps to reproduce, error messages if applicable
            
            PRIORITY GUIDELINES:
            - Critical: Data loss, security issues, complete app crashes blocking all users
            - High: Major functionality broken, affecting many users
            - Medium: Minor bugs, usability issues, standard feature requests
            - Low: Minor enhancements, cosmetic issues, praise feedback
            
            OUTPUT FORMAT - Return ONLY a valid JSON array like this example:
            [
              {{
                "ticket_id": "TKT-001",
                "source_id": "REV001",
                "source_type": "app_review",
                "title": "App crashes when creating new project on iOS 17",
                "description": "User reports consistent app crashes when attempting to create new projects after updating to version 2.1.3. This is blocking their workflow.",
                "category": "Bug",
                "priority": "High",
                "technical_details": "Device: iPhone 14 Pro, iOS 17.1.2, App Version: 2.1.3. Steps: Open app > Click New Project > App crashes."
              }}
            ]
            
            IMPORTANT: Return ONLY the JSON array, no other text or explanation.""",
            expected_output="""A valid JSON array containing ticket objects with all required fields populated.""",
            agent=self.ticket_creator_agent
        )
    
    def review_tickets_task(self, tickets_json: str) -> Task:
        """Create a task to review tickets."""
        return Task(
            description=f"""Review the following generated tickets for quality:
            {tickets_json}
            
            Check for:
            1. Completeness: All required fields present
            2. Accuracy: Correct categorization and priority
            3. Clarity: Title and description are clear
            4. Consistency: Formatting is consistent
            
            For each ticket, provide:
            - Pass/fail status
            - Issues found (if any)
            - Suggested improvements""",
            expected_output="""A JSON list of review results, each containing:
            - ticket_id: ticket ID
            - passed: boolean
            - issues: list of issues
            - suggestions: improvement suggestions""",
            agent=self.quality_critic_agent
        )
    
    def process_feedback(self, app_reviews_path: str, support_emails_path: str, 
                        output_dir: str) -> Dict[str, Any]:
        """
        Process feedback from CSV files through the entire pipeline.
        
        Args:
            app_reviews_path: Path to app store reviews CSV
            support_emails_path: Path to support emails CSV
            output_dir: Directory for output files
        
        Returns:
            Processing results and statistics
        """
        logger.info("Starting feedback processing pipeline")
        start_time = datetime.now()
        
        # Create output directory if needed
        os.makedirs(output_dir, exist_ok=True)
        
        results = {
            "start_time": start_time.isoformat(),
            "inputs": {
                "app_reviews": app_reviews_path,
                "support_emails": support_emails_path
            },
            "stages": {}
        }
        
        # Stage 1: Read CSV files
        logger.info("Stage 1: Reading CSV files")
        try:
            # Read app reviews
            if os.path.exists(app_reviews_path):
                df_reviews = pd.read_csv(app_reviews_path)
                reviews_data = df_reviews.to_dict('records')
                results["stages"]["read_reviews"] = {
                    "success": True,
                    "count": len(reviews_data)
                }
            else:
                reviews_data = []
                results["stages"]["read_reviews"] = {
                    "success": False,
                    "error": "File not found"
                }
            
            # Read support emails
            if os.path.exists(support_emails_path):
                df_emails = pd.read_csv(support_emails_path)
                emails_data = df_emails.to_dict('records')
                results["stages"]["read_emails"] = {
                    "success": True,
                    "count": len(emails_data)
                }
            else:
                emails_data = []
                results["stages"]["read_emails"] = {
                    "success": False,
                    "error": "File not found"
                }
        except Exception as e:
            logger.error(f"Error reading CSV files: {e}")
            results["stages"]["read_csv"] = {"success": False, "error": str(e)}
            return results
        
        # Convert to FeedbackItem objects
        self.feedback_items = []
        for review in reviews_data:
            self.feedback_items.append(FeedbackItem(
                source_id=str(review.get('review_id', '')),
                source_type='app_review',
                content=review.get('review_text', ''),
                metadata=review
            ))
        
        for email in emails_data:
            self.feedback_items.append(FeedbackItem(
                source_id=str(email.get('email_id', '')),
                source_type='support_email',
                content=f"{email.get('subject', '')}\n\n{email.get('body', '')}",
                metadata=email
            ))
        
        logger.info(f"Loaded {len(self.feedback_items)} feedback items")
        
        # Stage 2-6: Process with CrewAI
        # For efficiency, we'll process in batches
        batch_size = 5
        all_tickets = []
        all_reviews = []
        
        for i in range(0, len(self.feedback_items), batch_size):
            batch = self.feedback_items[i:i+batch_size]
            logger.info(f"Processing batch {i//batch_size + 1}/{(len(self.feedback_items)-1)//batch_size + 1}")
            
            # Create crew for this batch
            crew = self._create_processing_crew(batch)
            
            try:
                crew_result = crew.kickoff()
                
                # Parse results
                batch_tickets = self._parse_tickets_from_result(crew_result, batch)
                all_tickets.extend(batch_tickets)
                
            except Exception as e:
                logger.error(f"Error processing batch: {e}")
                results["stages"][f"batch_{i}"] = {"success": False, "error": str(e)}
        
        self.tickets = all_tickets
        
        # Save outputs
        output_tickets_path = os.path.join(output_dir, "generated_tickets.csv")
        self._save_tickets(output_tickets_path)
        
        # Save processing log
        log_path = os.path.join(output_dir, "processing_log.csv")
        self._save_processing_log(log_path)
        
        # Calculate metrics
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        results.update({
            "end_time": end_time.isoformat(),
            "duration_seconds": duration,
            "total_feedback": len(self.feedback_items),
            "total_tickets": len(self.tickets),
            "outputs": {
                "tickets": output_tickets_path,
                "log": log_path
            }
        })
        
        logger.info(f"Processing complete. Generated {len(self.tickets)} tickets in {duration:.2f}s")
        return results
    
    def _create_processing_crew(self, feedback_batch: List[FeedbackItem]) -> Crew:
        """Create a CrewAI crew for processing a batch of feedback with all 5 agents."""
        
        # Prepare feedback data for tasks
        feedback_json = json.dumps([{
            "source_id": f.source_id,
            "source_type": f.source_type,
            "content": f.content,
            "metadata": f.metadata
        } for f in feedback_batch], indent=2)
        
        # Create the full 5-stage pipeline with proper task chaining:
        
        # Stage 1: Classify all feedback items
        classify_task = self.classify_feedback_task(feedback_json)
        
        # Stage 2: Analyze bugs (uses classification context)
        analyze_task = self.analyze_bug_task(feedback_json)
        analyze_task.context = [classify_task]
        
        # Stage 3: Extract feature requests (uses classification context)
        feature_task = self.extract_feature_task(feedback_json)
        feature_task.context = [classify_task]
        
        # Stage 4: Create tickets (uses all previous analysis)
        create_task = self.create_ticket_task(feedback_json)
        create_task.context = [classify_task, analyze_task, feature_task]
        
        # Stage 5: Review ticket quality
        review_task = self.review_tickets_task("Review the tickets created in the previous task")
        review_task.context = [create_task]
        
        # Create crew with all 5 agents
        crew = Crew(
            agents=[
                self.classifier_agent,
                self.bug_analyzer_agent, 
                self.feature_extractor_agent, 
                self.ticket_creator_agent,
                self.quality_critic_agent
            ],
            tasks=[classify_task, analyze_task, feature_task, create_task, review_task],
            process=Process.sequential,
            verbose=True
        )
        
        return crew
    
    def _parse_tickets_from_result(self, result: Any, batch: List[FeedbackItem]) -> List[Ticket]:
        """Parse tickets from crew result with improved extraction logic."""
        tickets = []
        ticket_counter = len(self.tickets) + 1  # Continue numbering from existing tickets
        
        try:
            # Extract string from CrewAI result
            result_str = str(result)
            
            # Try multiple JSON extraction patterns
            import re
            tickets_data = None
            
            # Pattern 1: Look for JSON array
            json_match = re.search(r'\[\s*\{.*?\}\s*\]', result_str, re.DOTALL)
            if json_match:
                try:
                    tickets_data = json.loads(json_match.group())
                except json.JSONDecodeError:
                    pass
            
            # Pattern 2: Look for multiple JSON objects
            if not tickets_data:
                json_objects = re.findall(r'\{[^{}]*"ticket_id"[^{}]*\}', result_str)
                if json_objects:
                    tickets_data = []
                    for obj_str in json_objects:
                        try:
                            tickets_data.append(json.loads(obj_str))
                        except json.JSONDecodeError:
                            continue
            
            # Pattern 3: Extract from raw output attribute if available
            if not tickets_data and hasattr(result, 'raw'):
                raw_str = str(result.raw)
                json_match = re.search(r'\[\s*\{.*?\}\s*\]', raw_str, re.DOTALL)
                if json_match:
                    try:
                        tickets_data = json.loads(json_match.group())
                    except json.JSONDecodeError:
                        pass
            
            # If parsing succeeded, create tickets from parsed data
            if tickets_data and len(tickets_data) > 0:
                for t_data in tickets_data:
                    if isinstance(t_data, dict):
                        ticket = Ticket(
                            ticket_id=t_data.get("ticket_id", f"TKT-{ticket_counter:03d}"),
                            source_id=str(t_data.get("source_id", "")),
                            source_type=str(t_data.get("source_type", "")),
                            title=str(t_data.get("title", "Untitled Ticket"))[:200],
                            description=str(t_data.get("description", ""))[:1000],
                            category=str(t_data.get("category", "Unknown")),
                            priority=str(t_data.get("priority", "Medium")),
                            technical_details=str(t_data.get("technical_details", ""))[:500],
                            created_at=datetime.now().isoformat()
                        )
                        tickets.append(ticket)
                        ticket_counter += 1
            else:
                # Fallback: Create meaningful tickets from the batch feedback
                logger.warning("Could not parse JSON from LLM output, creating fallback tickets")
                for item in batch:
                    # Extract a meaningful title from content
                    content_preview = item.content[:100].replace('\n', ' ').strip()
                    if len(content_preview) > 80:
                        content_preview = content_preview[:77] + "..."
                    
                    # Determine category based on simple heuristics
                    content_lower = item.content.lower()
                    if any(word in content_lower for word in ['crash', 'bug', 'error', 'broken', 'not working', 'fails']):
                        category = "Bug"
                        priority = "High"
                    elif any(word in content_lower for word in ['please add', 'would like', 'feature', 'request', 'need']):
                        category = "Feature Request"
                        priority = "Medium"
                    elif any(word in content_lower for word in ['love', 'great', 'amazing', 'excellent', 'thank']):
                        category = "Praise"
                        priority = "Low"
                    elif any(word in content_lower for word in ['disappointed', 'terrible', 'worst', 'hate', 'refund']):
                        category = "Complaint"
                        priority = "Medium"
                    else:
                        category = "Unknown"
                        priority = "Medium"
                    
                    tickets.append(Ticket(
                        ticket_id=f"TKT-{ticket_counter:03d}",
                        source_id=item.source_id,
                        source_type=item.source_type,
                        title=content_preview or f"Feedback from {item.source_id}",
                        description=item.content[:500],
                        category=category,
                        priority=priority,
                        technical_details=json.dumps(item.metadata) if item.metadata else "",
                        created_at=datetime.now().isoformat()
                    ))
                    ticket_counter += 1
                    
        except Exception as e:
            logger.error(f"Error parsing tickets: {e}")
            # Create fallback tickets with meaningful content
            for item in batch:
                content_preview = item.content[:80].replace('\n', ' ').strip()
                if len(content_preview) > 77:
                    content_preview = content_preview[:74] + "..."
                    
                tickets.append(Ticket(
                    ticket_id=f"TKT-{ticket_counter:03d}",
                    source_id=item.source_id,
                    source_type=item.source_type,
                    title=content_preview or f"Feedback from {item.source_id}",
                    description=item.content[:500],
                    category="Unknown",
                    priority="Medium",
                    technical_details="",
                    created_at=datetime.now().isoformat()
                ))
                ticket_counter += 1
        
        return tickets
    
    def _save_tickets(self, output_path: str) -> None:
        """Save tickets to CSV."""
        if not self.tickets:
            logger.warning("No tickets to save")
            return
        
        tickets_data = [{
            "ticket_id": t.ticket_id,
            "source_id": t.source_id,
            "source_type": t.source_type,
            "title": t.title,
            "description": t.description,
            "category": t.category,
            "priority": t.priority,
            "technical_details": t.technical_details,
            "created_at": t.created_at,
            "status": t.status,
            "reviewed": t.reviewed,
            "review_notes": t.review_notes
        } for t in self.tickets]
        
        df = pd.DataFrame(tickets_data)
        df.to_csv(output_path, index=False)
        logger.info(f"Saved {len(tickets_data)} tickets to {output_path}")
    
    def _save_processing_log(self, log_path: str) -> None:
        """Save processing log to CSV."""
        if not self.processing_log:
            # Create basic log
            self.processing_log = [{
                "timestamp": datetime.now().isoformat(),
                "event": "processing_complete",
                "feedback_count": len(self.feedback_items),
                "ticket_count": len(self.tickets)
            }]
        
        df = pd.DataFrame(self.processing_log)
        df.to_csv(log_path, index=False)
        logger.info(f"Saved processing log to {log_path}")
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get processing statistics."""
        if not self.tickets:
            return {"error": "No tickets generated yet"}
        
        categories = {}
        priorities = {}
        
        for ticket in self.tickets:
            categories[ticket.category] = categories.get(ticket.category, 0) + 1
            priorities[ticket.priority] = priorities.get(ticket.priority, 0) + 1
        
        return {
            "total_tickets": len(self.tickets),
            "by_category": categories,
            "by_priority": priorities,
            "reviewed": sum(1 for t in self.tickets if t.reviewed),
            "pending_review": sum(1 for t in self.tickets if not t.reviewed)
        }


if __name__ == "__main__":
    # Test the crew
    print("Testing Feedback Analysis Crew")
    print("=" * 50)
    
    crew = FeedbackAnalysisCrew()
    print(f"Created crew with {len(crew.agents)} agents")
    print("\nAgents:")
    for agent in crew.agents:
        print(f"  - {agent.role}")
