"""
Feedback Analysis System
========================
Intelligent User Feedback Analysis and Action System
using CrewAI multi-agent architecture.

Version: 1.0.0
Python: 3.9+
"""

__version__ = "1.0.0"
__author__ = "Capstone Project Team"

from .agents import FeedbackAnalysisCrew
from .providers import get_llm

__all__ = ["FeedbackAnalysisCrew", "get_llm"]
