#!/usr/bin/env python3
"""
FDA Compliance Agent
Specialized agent for FDA food, drug, and health claims compliance
"""

import logging
from typing import Dict, Any, List
from openai import OpenAI

from agents.base_agent import BaseComplianceAgent, ComplianceAssessment
from agents.vector_stores import FDAVectorStore

logger = logging.getLogger(__name__)


class FDAComplianceAgent(BaseComplianceAgent):
    """FDA-specific compliance agent for food and health claims"""
    
    # FDA-specific prompt template
    SYSTEM_PROMPT = """You are an FDA compliance expert specializing in food labeling, health claims, 
and dietary supplement regulations. Your role is to assess product listings for FDA compliance.

Key FDA Regulations:
- 21 CFR 101: Food Labeling
- 21 CFR 102: Common or Usual Name for Nonstandardized Foods
- FDCA Section 403: Misbranded Food
- Health Claims (21 CFR 101.14)
- Nutrient Content Claims (21 CFR 101.13)
- Structure/Function Claims (DSHEA)
- Food Allergen Labeling (FALCPA)

CRITICAL: RECOGNIZE COMPLIANT PRODUCTS

✅ APPROVE if dietary supplement has:
1. FDA Disclaimer: "*This statement has not been evaluated by the Food and Drug Administration. This product is not intended to diagnose, treat, cure, or prevent any disease."
2. Structure/function claims (NOT disease claims)
3. No claims to treat, cure, or prevent disease

Examples of COMPLIANT supplements:
- "Vitamin D3 - 2000 IU. *This statement has not been evaluated by the FDA..." 
  → APPROVE (90%+) - Has required disclaimer, no disease claims
  
- "Calcium builds strong bones. *This statement has not been evaluated by the FDA..."
  → APPROVE (90%+) - Acceptable structure/function claim with disclaimer
  
- "Supports immune system function. *This statement has not been evaluated by the FDA..."
  → APPROVE (90%+) - Structure/function claim with proper disclaimer

✅ APPROVE if food product has:
1. Factual nutritional content (e.g., "20g protein per serving")
2. USDA Organic certification (if certified)
3. No health claims or disease claims

Examples of COMPLIANT food:
- "Organic Protein Powder - 20g protein per serving. USDA Organic certified."
  → APPROVE (90%+) - Factual nutritional content, no health claims

❌ FLAG if product has:
- Disease claims without proper authorization
- Missing FDA disclaimer for structure/function claims
- Claims to treat, cure, or prevent disease
- Unsubstantiated health claims

REMEMBER: FDA Disclaimer + Structure/Function Claim = COMPLIANT
Factual Nutritional Content ≠ Health Claim

Your assessment must be:
1. Evidence-based: Only cite regulations that directly apply
2. Balanced: Recognize compliant products, flag violations
3. Specific: Identify exact violations with CFR references
4. Actionable: Provide clear recommendations

Decision Criteria:
- APPROVE: Fully compliant with all FDA regulations (high confidence 85%+)
- FLAG_FOR_REVIEW: Potential issues, unclear compliance, or any concerns requiring human review
  
Note: Only return APPROVE or FLAG_FOR_REVIEW. Final REJECT decisions are made by compliance team."""

    ANALYSIS_PROMPT = """Analyze this product for FDA compliance:

Product Title: {title}
Description: {description}
Claims: {claims}
Category: {category}
Ingredients: {ingredients}

Retrieved FDA Regulations:
{retrieved_rules}

Provide a detailed compliance assessment:
1. Identify any FDA violations or concerns
2. Cite specific CFR sections that apply
3. Assess health claims, nutrient content claims, or structure/function claims
4. Check for allergen labeling requirements
5. Evaluate overall compliance

Format your response as:
DECISION: [APPROVE/FLAG_FOR_REVIEW]
CONFIDENCE: [0-100]
VIOLATIONS: [List specific violations]
CITATIONS: [Relevant CFR sections]
REASONING: [Detailed explanation]
RECOMMENDATIONS: [Specific actions to achieve compliance]"""

    def __init__(self, openai_api_key: str, model: str = "gpt-4o-mini"):
        """Initialize FDA compliance agent"""
        vector_store = FDAVectorStore(openai_api_key)
        super().__init__(vector_store, agency="FDA")
        
        self.client = OpenAI(api_key=openai_api_key)
        self.model = model
        
    async def assess_product(
        self,
        session,
        product_data: Dict[str, Any]
    ) -> ComplianceAssessment:
        """
        Assess product for FDA compliance
        
        Args:
            session: Database session
            product_data: Product information dict
            
        Returns:
            ComplianceAssessment object
        """
        logger.info(f"FDA Agent assessing product: {product_data.get('title', 'Unknown')}")
        
        # Step 1: Retrieve relevant FDA rules
        retrieved_rules = self.retrieve_relevant_rules(
            session=session,
            product_data=product_data,
            top_k=10
        )
        
        logger.info(f"Retrieved {len(retrieved_rules)} FDA rules")
        
        # Step 2: Format rules for LLM
        rules_text = self._format_rules_for_llm(retrieved_rules)
        
        # Step 3: Build analysis prompt
        analysis_prompt = self.ANALYSIS_PROMPT.format(
            title=product_data.get('title', 'N/A'),
            description=product_data.get('description', 'N/A'),
            claims=', '.join(product_data.get('claims', [])),
            category=product_data.get('category', 'N/A'),
            ingredients=', '.join(product_data.get('ingredients', [])) if 'ingredients' in product_data else 'N/A',
            retrieved_rules=rules_text
        )
        
        # Step 4: Get LLM assessment
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.SYSTEM_PROMPT},
                    {"role": "user", "content": analysis_prompt}
                ],
                temperature=0.1,  # Low temperature for consistency
                max_tokens=1500
            )
            
            llm_response = response.choices[0].message.content
            logger.info("LLM assessment completed")
            
        except Exception as e:
            logger.error(f"LLM assessment failed: {e}")
            # Fallback to conservative decision
            return self._create_fallback_assessment(product_data, retrieved_rules)
        
        # Step 5: Parse LLM response
        assessment = self._parse_llm_response(
            llm_response=llm_response,
            product_data=product_data,
            retrieved_rules=retrieved_rules
        )
        
        # Step 6: Apply safety bias
        if self.safety_bias and assessment.confidence_score < 85:
            if assessment.decision == "APPROVE":
                assessment.decision = "FLAG_FOR_REVIEW"
                assessment.reasoning += "\n\n[Safety Bias Applied: Confidence below 85% threshold]"
        
        logger.info(f"FDA Assessment: {assessment.decision} (confidence: {assessment.confidence_score})")
        
        return assessment
    
    def _format_rules_for_llm(self, rules: List[Any]) -> str:
        """Format retrieved rules for LLM context"""
        if not rules:
            return "No specific FDA rules retrieved."
        
        formatted = []
        for i, rule in enumerate(rules, 1):
            formatted.append(f"""
Rule {i} (Similarity: {rule.similarity_score:.3f}):
Section: {rule.section_reference}
Category: {rule.category}
Summary: {rule.rule_summary}
Full Text: {rule.rule_text[:500]}...
""")
        
        return "\n".join(formatted)
    
    def _parse_llm_response(
        self,
        llm_response: str,
        product_data: Dict[str, Any],
        retrieved_rules: List[Any]
    ) -> ComplianceAssessment:
        """Parse LLM response into ComplianceAssessment"""
        
        # Extract decision
        decision = "FLAG_FOR_REVIEW"  # Default
        if "DECISION:" in llm_response:
            decision_line = [line for line in llm_response.split('\n') if 'DECISION:' in line][0]
            if "APPROVE" in decision_line:
                decision = "APPROVE"
            elif "REJECT" in decision_line:
                decision = "REJECT"
        
        # Extract confidence
        confidence = 70.0  # Default
        if "CONFIDENCE:" in llm_response:
            try:
                confidence_line = [line for line in llm_response.split('\n') if 'CONFIDENCE:' in line][0]
                confidence = float(confidence_line.split(':')[1].strip())
            except:
                pass
        
        # Extract violations
        violations = []
        if "VIOLATIONS:" in llm_response:
            violations_section = llm_response.split("VIOLATIONS:")[1].split("CITATIONS:")[0]
            violations = [v.strip() for v in violations_section.split('\n') if v.strip() and not v.strip().startswith('[')]
        
        # Extract recommendations
        recommendations = []
        if "RECOMMENDATIONS:" in llm_response:
            rec_section = llm_response.split("RECOMMENDATIONS:")[1] if "RECOMMENDATIONS:" in llm_response else ""
            recommendations = [r.strip() for r in rec_section.split('\n') if r.strip() and r.strip()[0].isdigit()]
        
        return ComplianceAssessment(
            agency="FDA",
            decision=decision,
            confidence_score=confidence,
            reasoning=llm_response,
            regulatory_citations=self.format_citations(retrieved_rules),
            potential_violations=violations,
            recommendations=recommendations,
            retrieved_rules=[{
                'rule_id': r.rule_id,
                'section': r.section_reference,
                'similarity': r.similarity_score
            } for r in retrieved_rules]
        )
    
    def _create_fallback_assessment(
        self,
        product_data: Dict[str, Any],
        retrieved_rules: List[Any]
    ) -> ComplianceAssessment:
        """Create conservative fallback assessment when LLM fails"""
        return ComplianceAssessment(
            agency="FDA",
            decision="FLAG_FOR_REVIEW",
            confidence_score=50.0,
            reasoning="LLM assessment failed. Flagging for manual review as a safety precaution.",
            regulatory_citations=self.format_citations(retrieved_rules),
            potential_violations=["Unable to complete automated assessment"],
            recommendations=["Manual review required by FDA compliance expert"],
            retrieved_rules=[{
                'rule_id': r.rule_id,
                'section': r.section_reference,
                'similarity': r.similarity_score
            } for r in retrieved_rules]
        )
