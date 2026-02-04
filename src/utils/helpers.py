"""
Utility Helpers
===============
Common utility functions for the feedback analysis system.
"""

import os
import re
import json
import hashlib
from datetime import datetime
from typing import Dict, List, Any, Optional
import pandas as pd


def generate_id(prefix: str = "ID") -> str:
    """Generate a unique ID with prefix."""
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    random_suffix = hashlib.md5(str(datetime.now().timestamp()).encode()).hexdigest()[:6]
    return f"{prefix}-{timestamp}-{random_suffix.upper()}"


def sanitize_text(text: str, max_length: int = 500) -> str:
    """Sanitize text for safe processing."""
    if not text:
        return ""
    
    # Remove excessive whitespace
    text = re.sub(r'\s+', ' ', text)
    
    # Remove special characters that might cause issues
    text = re.sub(r'[<>\{\}]', '', text)
    
    # Truncate if too long
    if len(text) > max_length:
        text = text[:max_length] + "..."
    
    return text.strip()


def extract_json_from_text(text: str) -> Optional[List[Dict]]:
    """Extract JSON array from text response."""
    try:
        # Look for JSON array pattern
        match = re.search(r'\[.*\]', text, re.DOTALL)
        if match:
            return json.loads(match.group())
        
        # Try parsing the whole text
        return json.loads(text)
    except json.JSONDecodeError:
        return None


def categorize_priority(category: str, content: str) -> str:
    """Determine priority based on category and content."""
    content_lower = content.lower()
    
    # Critical keywords
    critical_keywords = ['crash', 'data loss', 'urgent', 'critical', 'broken', 'not working', 
                        'unable to', 'cannot access', 'security', 'hack']
    
    # High priority keywords
    high_keywords = ['login', 'sync', 'error', 'bug', 'issue', 'problem', 'failed']
    
    # Check for critical
    if any(kw in content_lower for kw in critical_keywords):
        return "Critical"
    
    # Check for high
    if category == "Bug" and any(kw in content_lower for kw in high_keywords):
        return "High"
    
    # Default priorities by category
    priority_map = {
        "Bug": "Medium",
        "Feature Request": "Low",
        "Praise": "Low",
        "Complaint": "Medium",
        "Spam": "Low"
    }
    
    return priority_map.get(category, "Medium")


def format_ticket_title(category: str, content: str, max_length: int = 100) -> str:
    """Format a concise ticket title from content."""
    # Extract first sentence or first 10 words
    sentences = content.split('.')
    first_sentence = sentences[0] if sentences else content
    
    words = first_sentence.split()[:10]
    title = ' '.join(words)
    
    # Add category prefix
    if category == "Bug":
        prefix = "Fix: "
    elif category == "Feature Request":
        prefix = "Feature: "
    elif category == "Complaint":
        prefix = "Address: "
    else:
        prefix = ""
    
    title = prefix + title
    
    if len(title) > max_length:
        title = title[:max_length-3] + "..."
    
    return title


def load_csv_safe(file_path: str) -> Optional[pd.DataFrame]:
    """Safely load a CSV file with error handling."""
    try:
        if not os.path.exists(file_path):
            return None
        
        df = pd.read_csv(file_path)
        return df
    except Exception as e:
        print(f"Error loading CSV {file_path}: {e}")
        return None


def save_csv_safe(df: pd.DataFrame, file_path: str) -> bool:
    """Safely save a DataFrame to CSV."""
    try:
        # Create directory if needed
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        
        df.to_csv(file_path, index=False)
        return True
    except Exception as e:
        print(f"Error saving CSV {file_path}: {e}")
        return False


def merge_dataframes(df1: pd.DataFrame, df2: pd.DataFrame, 
                     on: Optional[str] = None) -> pd.DataFrame:
    """Merge two dataframes safely."""
    if on and on in df1.columns and on in df2.columns:
        return pd.merge(df1, df2, on=on, how='outer')
    else:
        return pd.concat([df1, df2], ignore_index=True)


def calculate_statistics(tickets: List[Dict]) -> Dict[str, Any]:
    """Calculate statistics from tickets."""
    if not tickets:
        return {}
    
    df = pd.DataFrame(tickets)
    
    stats = {
        "total_tickets": len(tickets),
        "by_category": df['category'].value_counts().to_dict() if 'category' in df.columns else {},
        "by_priority": df['priority'].value_counts().to_dict() if 'priority' in df.columns else {},
        "by_status": df['status'].value_counts().to_dict() if 'status' in df.columns else {},
    }
    
    # Calculate reviewed percentage
    if 'reviewed' in df.columns:
        reviewed_count = df['reviewed'].sum()
        stats['reviewed_percentage'] = (reviewed_count / len(tickets)) * 100
    
    return stats


def validate_ticket(ticket: Dict) -> List[str]:
    """Validate a ticket and return list of issues."""
    issues = []
    
    required_fields = ['ticket_id', 'title', 'description', 'category', 'priority']
    
    for field in required_fields:
        if field not in ticket or not ticket[field]:
            issues.append(f"Missing required field: {field}")
    
    # Validate category
    valid_categories = ['Bug', 'Feature Request', 'Praise', 'Complaint', 'Spam']
    if ticket.get('category') not in valid_categories:
        issues.append(f"Invalid category: {ticket.get('category')}")
    
    # Validate priority
    valid_priorities = ['Critical', 'High', 'Medium', 'Low']
    if ticket.get('priority') not in valid_priorities:
        issues.append(f"Invalid priority: {ticket.get('priority')}")
    
    return issues


def format_datetime(dt: Optional[datetime] = None, 
                   format_str: str = "%Y-%m-%d %H:%M:%S") -> str:
    """Format datetime to string."""
    if dt is None:
        dt = datetime.now()
    return dt.strftime(format_str)


def parse_datetime(date_string: str, 
                   format_str: str = "%Y-%m-%d %H:%M:%S") -> Optional[datetime]:
    """Parse string to datetime."""
    try:
        return datetime.strptime(date_string, format_str)
    except ValueError:
        return None


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """Truncate text to maximum length."""
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix


def count_words(text: str) -> int:
    """Count words in text."""
    return len(text.split())


def estimate_reading_time(text: str, wpm: int = 200) -> int:
    """Estimate reading time in seconds."""
    word_count = count_words(text)
    return int((word_count / wpm) * 60)


class ProcessingTimer:
    """Context manager for timing operations."""
    
    def __init__(self, name: str = "Operation"):
        self.name = name
        self.start_time = None
        self.end_time = None
    
    def __enter__(self):
        self.start_time = datetime.now()
        return self
    
    def __exit__(self, *args):
        self.end_time = datetime.now()
        duration = (self.end_time - self.start_time).total_seconds()
        print(f"{self.name} completed in {duration:.2f}s")
    
    @property
    def duration(self) -> float:
        if self.end_time and self.start_time:
            return (self.end_time - self.start_time).total_seconds()
        return 0.0


if __name__ == "__main__":
    # Test utilities
    print("Testing utility functions")
    print("=" * 50)
    
    print(f"\nGenerated ID: {generate_id('TEST')}")
    print(f"Sanitized text: {sanitize_text('  Hello   World!!!  ')}")
    print(f"Priority for Bug: {categorize_priority('Bug', 'App crashes on login')}")
    print(f"Formatted title: {format_ticket_title('Bug', 'App crashes when I try to open settings')}")
    
    with ProcessingTimer("Test operation"):
        import time
        time.sleep(0.5)
