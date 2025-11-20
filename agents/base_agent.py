#!/usr/bin/env python3
"""
Base Agent Class
Common functionality and interface for all compliance agents
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import logging
import asyncio

from agents.vector_stores import BaseAgentVectorStore

logger = logging.getLogger(__name__)


@dataclass
class ComplianceAssessment:
    """Result of compliance assessment"""
    agency: str
    decision: str  # APPROVE, FLAG_FOR_REVIEW, REJECT
    confidence_score: float  # 0-100
    reasoning: str
    regulatory_citations: List[Dict[str, Any]]
    potential_violations: List[str]
    recommendations: List[str]
    retrieved_rules: List[Dict[str, Any]]


class BaseComplianceAgent(ABC):
    """Base class for all compliance agents"""
    
    def __init__(self, vector_store: BaseAgentVectorStore, agency: str):
        self.vector_store = vector_store
        self.agency = agency
        self.safety_bias = True  # Default to safety-first approach
        
    @abstractmethod
    async def assess_product(
        self,
        session,
        product_data: Dict[str, Any]
    ) -> ComplianceAssessment:
        """
        Assess product compliance
        
        Args:
            session: Database session
            product_data: Product information
            
        Returns:
            ComplianceAssessment object
        """
        pass
    
    def retrieve_relevant_rules(
        self,
        session,
        product_data: Dict[str, Any],
        top_k: int = 10
    ) -> List[Any]:
        """
        Retrieve relevant rules for product assessment
        
        Args:
            session: Database session
            product_data: Product information
            top_k: Number of rules to retrieve
            
        Returns:
            List of SearchResult objects
        """
        return self.vector_store.search_by_product(
            session=session,
            product_data=product_data,
            top_k=top_k
        )
    
    def apply_safety_bias(
        self,
        confidence_score: float,
        threshold: float = 85.0
    ) -> str:
        """
        Apply safety bias to decision making
        
        Args:
            confidence_score: Confidence in compliance (0-100)
            threshold: Threshold for approval
            
        Returns:
            Decision string (APPROVE, FLAG_FOR_REVIEW, REJECT)
        """
        if not self.safety_bias:
            # Without safety bias, use standard thresholds
            if confidence_score >= 90:
                return "APPROVE"
            elif confidence_score >= 70:
                return "FLAG_FOR_REVIEW"
            else:
                return "REJECT"
        else:
            # With safety bias, be more conservative
            if confidence_score >= threshold:
                return "APPROVE"
            elif confidence_score >= 60:
                return "FLAG_FOR_REVIEW"
            else:
                return "REJECT"
    
    def format_citations(self, search_results: List[Any]) -> List[Dict[str, Any]]:
        """Format search results as regulatory citations"""
        citations = []
        
        for result in search_results:
            citations.append({
                'rule_id': result.rule_id,
                'section_reference': result.section_reference,
                'agency': result.agency,
                'category': result.category,
                'summary': result.rule_summary,
                'similarity_score': result.similarity_score
            })
        
        return citations
    
    def get_statistics(self, session) -> Dict[str, Any]:
        """Get agent statistics"""
        return self.vector_store.get_statistics(session)