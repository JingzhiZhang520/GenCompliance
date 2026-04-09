#!/usr/bin/env python3
"""
Multi-Agent Orchestrator
Coordinates FDA, CPSC, and FTC compliance agents for comprehensive product assessment
"""

import logging
from typing import Dict, Any, List
from dataclasses import dataclass
from datetime import datetime
import time

from agents.fda_agent import FDAComplianceAgent
from agents.cpsc_agent import CPSCComplianceAgent
from agents.ftc_agent import FTCComplianceAgent
from agents.base_agent import ComplianceAssessment

logger = logging.getLogger(__name__)


@dataclass
class MultiAgentAssessment:
    """Result of multi-agent compliance assessment"""
    product_title: str
    final_decision: str  # APPROVE, FLAG_FOR_REVIEW, REJECT
    overall_confidence: float
    agent_assessments: Dict[str, ComplianceAssessment]
    aggregated_violations: List[str]
    aggregated_recommendations: List[str]
    processing_time_ms: int
    timestamp: str


class ComplianceOrchestrator:
    """Orchestrates multiple compliance agents for comprehensive assessment"""
    
    def __init__(self, openai_api_key: str, model: str = "gpt-4o-mini"):
        """Initialize orchestrator with all compliance agents"""
        self.fda_agent = FDAComplianceAgent(openai_api_key, model)
        self.cpsc_agent = CPSCComplianceAgent(openai_api_key, model)
        self.ftc_agent = FTCComplianceAgent(openai_api_key, model)
        
        self.safety_bias = True  # System-wide safety bias
        
        logger.info("Compliance Orchestrator initialized with FDA, CPSC, and FTC agents")
    
    def assess_product(
        self,
        session,
        product_data: Dict[str, Any],
        parallel: bool = False
    ) -> MultiAgentAssessment:
        """
        Assess product using all relevant compliance agents
        
        Args:
            session: Database session
            product_data: Product information dict
            parallel: Run agents in parallel (not implemented yet)
            
        Returns:
            MultiAgentAssessment with aggregated results
        """
        start_time = time.time()
        
        logger.info(f"Starting multi-agent assessment for: {product_data.get('title', 'Unknown')}")
        
        # Determine which agents are relevant
        relevant_agents = self._determine_relevant_agents(product_data)
        
        logger.info(f"Relevant agents: {', '.join(relevant_agents)}")
        
        # Run each relevant agent
        agent_assessments = {}
        
        if 'FDA' in relevant_agents:
            logger.info("Running FDA agent...")
            agent_assessments['FDA'] = self.fda_agent.assess_product(session, product_data)
        
        if 'CPSC' in relevant_agents:
            logger.info("Running CPSC agent...")
            agent_assessments['CPSC'] = self.cpsc_agent.assess_product(session, product_data)
        
        if 'FTC' in relevant_agents:
            logger.info("Running FTC agent...")
            agent_assessments['FTC'] = self.ftc_agent.assess_product(session, product_data)
        
        # Aggregate results
        final_assessment = self._aggregate_assessments(
            product_data=product_data,
            agent_assessments=agent_assessments,
            processing_time_ms=int((time.time() - start_time) * 1000)
        )
        
        logger.info(f"Multi-agent assessment complete: {final_assessment.final_decision} "
                   f"(confidence: {final_assessment.overall_confidence:.1f}%)")
        
        return final_assessment
    
    def _determine_relevant_agents(self, product_data: Dict[str, Any]) -> List[str]:
        """Determine which agents should assess this product"""
        relevant = []
        
        category = product_data.get('category', '').lower()
        title = product_data.get('title', '').lower()
        description = product_data.get('description', '').lower()
        claims = ' '.join(product_data.get('claims', [])).lower()
        
        text = f"{category} {title} {description} {claims}"
        
        # FDA: Food, supplements, health claims
        fda_keywords = ['food', 'supplement', 'vitamin', 'dietary', 'nutrition', 'health', 'organic']
        if any(keyword in text for keyword in fda_keywords):
            relevant.append('FDA')
        
        # CPSC: Toys, children's products, safety
        cpsc_keywords = ['toy', 'child', 'children', 'kid', 'baby', 'infant', 'safety']
        if any(keyword in text for keyword in cpsc_keywords):
            relevant.append('CPSC')
        
        # FTC: Always relevant for advertising claims
        relevant.append('FTC')
        
        # If no specific agency identified, run all
        if len(relevant) == 1 and relevant[0] == 'FTC':
            relevant = ['FDA', 'CPSC', 'FTC']
        
        return relevant
    
    def _aggregate_assessments(
        self,
        product_data: Dict[str, Any],
        agent_assessments: Dict[str, ComplianceAssessment],
        processing_time_ms: int
    ) -> MultiAgentAssessment:
        """Aggregate individual agent assessments into final decision"""
        
        # Collect all decisions
        decisions = [assessment.decision for assessment in agent_assessments.values()]
        confidences = [assessment.confidence_score for assessment in agent_assessments.values()]
        
        # Decision logic with safety bias
        final_decision = self._make_final_decision(decisions, confidences)
        
        # Calculate overall confidence (weighted average)
        overall_confidence = sum(confidences) / len(confidences) if confidences else 0.0
        
        # Aggregate violations
        all_violations = []
        for agency, assessment in agent_assessments.items():
            for violation in assessment.potential_violations:
                all_violations.append(f"[{agency}] {violation}")
        
        # Aggregate recommendations
        all_recommendations = []
        for agency, assessment in agent_assessments.items():
            for rec in assessment.recommendations:
                all_recommendations.append(f"[{agency}] {rec}")
        
        return MultiAgentAssessment(
            product_title=product_data.get('title', 'Unknown'),
            final_decision=final_decision,
            overall_confidence=overall_confidence,
            agent_assessments=agent_assessments,
            aggregated_violations=all_violations,
            aggregated_recommendations=all_recommendations,
            processing_time_ms=processing_time_ms,
            timestamp=datetime.now().isoformat()
        )
    
    def _make_final_decision(
        self,
        decisions: List[str],
        confidences: List[float]
    ) -> str:
        """
        Make final decision based on individual agent decisions
        
        Safety bias: If ANY agent rejects or flags, the final decision is conservative
        """
        
        # Count decision types
        reject_count = decisions.count("REJECT")
        flag_count = decisions.count("FLAG_FOR_REVIEW")
        approve_count = decisions.count("APPROVE")
        
        # Safety-first decision logic
        if reject_count > 0:
            # Any rejection = overall rejection
            return "REJECT"
        
        if flag_count > 0:
            # Any flag = overall flag
            return "FLAG_FOR_REVIEW"
        
        # All approved, but check confidence
        avg_confidence = sum(confidences) / len(confidences) if confidences else 0
        
        if self.safety_bias and avg_confidence < 85:
            # Low confidence = flag for review
            return "FLAG_FOR_REVIEW"
        
        return "APPROVE"
    
    def get_agent_statistics(self, session) -> Dict[str, Any]:
        """Get statistics for all agents"""
        return {
            'FDA': self.fda_agent.get_statistics(session),
            'CPSC': self.cpsc_agent.get_statistics(session),
            'FTC': self.ftc_agent.get_statistics(session)
        }
