"""
Tests for Feedback Agents Module
================================
"""

import os
import sys
import pytest
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.agents.feedback_agents import (
    FeedbackItem,
    Ticket,
    FeedbackAnalysisCrew,
)


class TestFeedbackItem:
    """Test FeedbackItem dataclass."""
    
    def test_basic_creation(self):
        item = FeedbackItem(
            source_id="REV001",
            source_type="app_review",
            content="Great app!"
        )
        assert item.source_id == "REV001"
        assert item.source_type == "app_review"
        assert item.content == "Great app!"
        assert item.category is None
        assert item.priority is None
    
    def test_full_creation(self):
        item = FeedbackItem(
            source_id="REV002",
            source_type="support_email",
            content="App crashes on login",
            metadata={"rating": 1, "platform": "iOS"},
            category="Bug",
            priority="High",
            technical_details="iOS 17, iPhone 14",
            confidence_score=0.95
        )
        assert item.category == "Bug"
        assert item.priority == "High"
        assert item.confidence_score == 0.95


class TestTicket:
    """Test Ticket dataclass."""
    
    def test_basic_creation(self):
        ticket = Ticket(
            ticket_id="TKT-001",
            source_id="REV001",
            source_type="app_review",
            title="Fix login crash",
            description="App crashes when logging in",
            category="Bug",
            priority="High",
            technical_details="iOS 17",
            created_at=datetime.now().isoformat()
        )
        assert ticket.ticket_id == "TKT-001"
        assert ticket.status == "open"
        assert ticket.reviewed is False
    
    def test_reviewed_ticket(self):
        ticket = Ticket(
            ticket_id="TKT-002",
            source_id="REV002",
            source_type="support_email",
            title="Add dark mode",
            description="Request for dark mode feature",
            category="Feature Request",
            priority="Low",
            technical_details="",
            created_at=datetime.now().isoformat(),
            reviewed=True,
            review_notes="Approved for next sprint"
        )
        assert ticket.reviewed is True
        assert ticket.review_notes == "Approved for next sprint"


class TestFeedbackAnalysisCrew:
    """Test FeedbackAnalysisCrew."""
    
    def test_initialization(self):
        crew = FeedbackAnalysisCrew()
        assert crew is not None
        assert crew.feedback_items == []
        assert crew.tickets == []
    
    def test_agents_created(self):
        crew = FeedbackAnalysisCrew()
        assert crew.csv_reader_agent is not None
        assert crew.classifier_agent is not None
        assert crew.bug_analyzer_agent is not None
        assert crew.feature_extractor_agent is not None
        assert crew.ticket_creator_agent is not None
        assert crew.quality_critic_agent is not None
    
    def test_statistics_empty(self):
        crew = FeedbackAnalysisCrew()
        stats = crew.get_statistics()
        assert "error" in stats
    
    def test_statistics_with_tickets(self):
        crew = FeedbackAnalysisCrew()
        crew.tickets = [
            Ticket(
                ticket_id="TKT-001",
                source_id="REV001",
                source_type="app_review",
                title="Bug fix",
                description="Fix crash",
                category="Bug",
                priority="High",
                technical_details="",
                created_at=datetime.now().isoformat()
            ),
            Ticket(
                ticket_id="TKT-002",
                source_id="REV002",
                source_type="support_email",
                title="Feature request",
                description="Add feature",
                category="Feature Request",
                priority="Low",
                technical_details="",
                created_at=datetime.now().isoformat(),
                reviewed=True
            )
        ]
        
        stats = crew.get_statistics()
        assert stats["total_tickets"] == 2
        assert stats["by_category"]["Bug"] == 1
        assert stats["by_category"]["Feature Request"] == 1
        assert stats["by_priority"]["High"] == 1
        assert stats["by_priority"]["Low"] == 1
        assert stats["reviewed"] == 1
        assert stats["pending_review"] == 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
