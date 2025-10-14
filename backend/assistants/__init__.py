"""
Domain-specific AI assistants package.
Contains specialized assistants for Legal, Medical, and Financial domains.
"""

from .legal_assistant import LegalAssistant
from .medical_assistant import MedicalAssistant
from .financial_assistant import FinancialAssistant

__all__ = [
    "LegalAssistant",
    "MedicalAssistant", 
    "FinancialAssistant"
]