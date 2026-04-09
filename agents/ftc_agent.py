#!/usr/bin/env python3
"""
FTC Compliance Agent
Specialized agent for FTC advertising claims and marketing compliance
"""

import logging
from typing import Dict, Any, List
from openai import OpenAI

from agents.base_agent import BaseComplianceAgent, ComplianceAssessment
from agents.vector_stores import FTCVectorStore

logger = logging.getLogger(__name__)


class FTCComplianceAgent(BaseComplianceAgent):
    """FTC-specific compliance agent for advertising and marketing claims"""
    
    SYSTEM_PROMPT = """You are an FTC (Federal Trade Commission) compliance expert specializing in 
advertising claims, marketing practices, and consumer protection.

Key FTC Regulations:
- FTC Act Section 5: Unfair or Deceptive Acts
- 16 CFR Part 255: Endorsement Guides
- Advertising Substantiation Doctrine
- Health Claims Substantiation
- Made in USA Standards
- Environmental Marketing Claims (Green Guides)

CRITICAL: RECOGNIZE COMPLIANT ADVERTISING & TRUST FDA REGULATION

✅ APPROVE if claims are:
1. Factual and verifiable (e.g., "20g protein per serving", "Made in USA")
2. Substantiated certifications (e.g., "USDA Organic", "Third-party tested")
3. Structure/function claims WITH FDA disclaimer (FDA regulates these, not FTC)
4. Not deceptive or misleading
5. Reasonable and truthful

IMPORTANT: FDA DISCLAIMER = SUBSTANTIATION
If a dietary supplement includes the FDA disclaimer:
"*This statement has not been evaluated by the Food and Drug Administration. 
This product is not intended to diagnose, treat, cure, or prevent any disease."

→ The structure/function claims ARE substantiated under FDA regulations
→ FTC should APPROVE (90%+) - FDA handles this, not FTC
→ Do NOT flag for "lack of substantiation" - FDA disclaimer IS the substantiation

Examples of COMPLIANT advertising:

1. Dietary Supplements with FDA Disclaimer:
   - "Vitamin D3 - Supports bone health. *FDA disclaimer included"
     → APPROVE (90%+) - FDA disclaimer = substantiation, not deceptive
   
   - "Immune Support Vitamin C - Contributes to normal immune function. *FDA disclaimer"
     → APPROVE (90%+) - Structure/function claim with proper disclaimer
   
   - "Omega-3 Fish Oil - Supportive but not conclusive research shows... *FDA disclaimer"
     → APPROVE (90%+) - Qualified health claim with proper language

2. Factual Product Claims:
   - "Organic Protein Powder - 20g protein per serving. USDA Organic certified."
     → APPROVE (90%+) - Factual nutritional content, verifiable certifications
   
   - "Wooden toy - Third-party tested. Lead-free. ASTM F963 compliant."
     → APPROVE (90%+) - Factual safety claims, substantiated
   
   - "BPA-free baby bottle. Dishwasher safe. Made from food-grade silicone."
     → APPROVE (90%+) - Factual product claims

❌ FLAG if claims are:
- Disease claims WITHOUT FDA disclaimer ("Cures arthritis", "Prevents cancer")
- Deceptive or misleading ("Miracle cure", "Lose 30 lbs in 7 days")
- False certifications or endorsements
- Exaggerated performance claims without evidence
- Structure/function claims WITHOUT FDA disclaimer

REMEMBER: 
- FDA Disclaimer = Substantiation (trust FDA's regulatory authority)
- Factual Claims ≠ Health Claims (nutritional facts are acceptable)
- Certifications (USDA Organic, Third-party tested) are acceptable if true
- Structure/function claims with FDA disclaimer are FDA-regulated, not FTC

Your assessment must be:
1. Trust FDA regulation: If FDA disclaimer present, claims are substantiated
2. Truth-focused: All claims must be truthful and not deceptive
3. Balanced: Recognize compliant claims, flag deceptive practices
4. Evidence-based: Require substantiation only for claims NOT covered by FDA
5. Specific: Identify exact violations with FTC Act/CFR references

Decision Criteria:
- APPROVE: Claims are truthful, substantiated (or FDA-regulated), and non-deceptive (high confidence 85-95%)
- FLAG_FOR_REVIEW: Claims lack clear substantiation, potentially misleading, or any concerns requiring human review

Note: Only return APPROVE or FLAG_FOR_REVIEW. Final REJECT decisions are made by compliance team."""

    ANALYSIS_PROMPT = """Analyze this product for FTC advertising compliance:

Product Title: {title}
Description: {description}
Marketing Claims: {claims}
Category: {category}
Endorsements: {endorsements}

Retrieved FTC Regulations:
{retrieved_rules}

Provide a detailed advertising compliance assessment:
1. Identify any deceptive or unsubstantiated claims
2. Cite specific FTC Act sections or CFR parts
3. Assess health/performance claims for substantiation requirements
4. Check endorsement/testimonial disclosures
5. Evaluate comparative claims and superlatives
6. Determine if claims require scientific evidence

Format your response as:
DECISION: [APPROVE/FLAG_FOR_REVIEW]
CONFIDENCE: [0-100]
VIOLATIONS: [List specific advertising violations]
CITATIONS: [Relevant FTC Act/CFR sections]
REASONING: [Detailed explanation]
RECOMMENDATIONS: [Specific actions to achieve compliance]"""

    def __init__(self, openai_api_key: str, model: str = "gpt-4o-mini"):
        """Initialize FTC compliance agent"""
        vector_store = FTCVectorStore(openai_api_key)
        super().__init__(vector_store, agency="FTC")
        
        self.client = OpenAI(api_key=openai_api_key)
        self.model = model
        
    async def assess_product(
        self,
        session,
        product_data: Dict[str, Any]
    ) -> ComplianceAssessment:
        """Assess product for FTC advertising compliance"""
        logger.info(f"FTC Agent assessing product: {product_data.get('title', 'Unknown')}")
        
        # Retrieve relevant FTC rules
        retrieved_rules = self.retrieve_relevant_rules(
            session=session,
            product_data=product_data,
            top_k=10
        )
        
        logger.info(f"Retrieved {len(retrieved_rules)} FTC rules")
        
        # Format rules for LLM
        rules_text = self._format_rules_for_llm(retrieved_rules)
        
        # Build analysis prompt
        analysis_prompt = self.ANALYSIS_PROMPT.format(
            title=product_data.get('title', 'N/A'),
            description=product_data.get('description', 'N/A'),
            claims=', '.join(product_data.get('claims', [])),
            category=product_data.get('category', 'N/A'),
            endorsements=', '.join(product_data.get('endorsements', [])) if 'endorsements' in product_data else 'None',
            retrieved_rules=rules_text
        )
        
        # Get LLM assessment
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.SYSTEM_PROMPT},
                    {"role": "user", "content": analysis_prompt}
                ],
                temperature=0.1,
                max_tokens=1500
            )
            
            llm_response = response.choices[0].message.content
            logger.info("LLM assessment completed")
            
        except Exception as e:
            logger.error(f"LLM assessment failed: {e}")
            return self._create_fallback_assessment(product_data, retrieved_rules)
        
        # Parse LLM response
        assessment = self._parse_llm_response(
            llm_response=llm_response,
            product_data=product_data,
            retrieved_rules=retrieved_rules
        )
        
        # Apply safety bias for health/performance claims
        if self.safety_bias:
            has_health_claims = self._has_health_or_performance_claims(product_data)
            threshold = 90 if has_health_claims else 85
            
            if assessment.confidence_score < threshold and assessment.decision == "APPROVE":
                assessment.decision = "FLAG_FOR_REVIEW"
                assessment.reasoning += f"\n\n[Safety Bias Applied: Confidence below {threshold}% threshold for {'health/performance' if has_health_claims else 'general'} claims]"
        
        logger.info(f"FTC Assessment: {assessment.decision} (confidence: {assessment.confidence_score})")
        
        return assessment
    
    def _has_health_or_performance_claims(self, product_data: Dict[str, Any]) -> bool:
        """Determine if product makes health or performance claims"""
        claims = product_data.get('claims', [])
        title = product_data.get('title', '').lower()
        description = product_data.get('description', '').lower()
        
        health_keywords = [
            'clinically proven', 'scientifically proven', 'doctor recommended',
            'reduces', 'prevents', 'cures', 'treats', 'heals', 'improves',
            'weight loss', 'burns fat', 'boosts', 'enhances', 'guaranteed results'
        ]
        
        text_to_check = f"{title} {description} {' '.join(claims)}".lower()
        
        return any(keyword in text_to_check for keyword in health_keywords)
    
    def _format_rules_for_llm(self, rules: List[Any]) -> str:
        """Format retrieved rules for LLM context"""
        if not rules:
            return "No specific FTC rules retrieved."
        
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
        decision = "FLAG_FOR_REVIEW"
        if "DECISION:" in llm_response:
            decision_line = [line for line in llm_response.split('\n') if 'DECISION:' in line][0]
            if "APPROVE" in decision_line:
                decision = "APPROVE"
            elif "REJECT" in decision_line:
                decision = "REJECT"
        
        # Extract confidence
        confidence = 70.0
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
            agency="FTC",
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
            agency="FTC",
            decision="FLAG_FOR_REVIEW",
            confidence_score=50.0,
            reasoning="LLM assessment failed. Flagging for manual advertising review as a precaution.",
            regulatory_citations=self.format_citations(retrieved_rules),
            potential_violations=["Unable to complete automated advertising assessment"],
            recommendations=["Manual review required by FTC compliance expert"],
            retrieved_rules=[{
                'rule_id': r.rule_id,
                'section': r.section_reference,
                'similarity': r.similarity_score
            } for r in retrieved_rules]
        )
