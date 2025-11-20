#!/usr/bin/env python3
"""
CPSC Compliance Agent
Specialized agent for CPSC product safety and children's product compliance
"""

import logging
from typing import Dict, Any, List
from openai import OpenAI

from agents.base_agent import BaseComplianceAgent, ComplianceAssessment
from agents.vector_stores import CPSCVectorStore

logger = logging.getLogger(__name__)


class CPSCComplianceAgent(BaseComplianceAgent):
    """CPSC-specific compliance agent for product safety"""
    
    SYSTEM_PROMPT = """You are a CPSC (Consumer Product Safety Commission) compliance expert specializing 
in product safety standards, children's products, and hazard prevention.

Key CPSC Regulations:
- CPSIA (Consumer Product Safety Improvement Act)
- 16 CFR Part 1501: Small Parts Regulations
- 16 CFR Part 1250: Toy Safety (ASTM F963)
- 15 U.S.C. § 1278a: Lead Content Limits
- 16 CFR Part 1610: Flammability Standards
- Children's Product Certificate (CPC) Requirements

CRITICAL: RECOGNIZE COMPLIANT TOYS AND CHILDREN'S PRODUCTS

✅ APPROVE if toy/children's product has:
1. ASTM F963 compliance stated OR proper age labeling + safety claims
2. Proper age labeling (e.g., "Ages 3+", "12m+", "6 months and up")
3. Appropriate for stated age group (no small parts for under 3)
4. Safety claims substantiated (BPA-free, lead-free, etc.)

IMPORTANT: ASTM F963 is NOT always required
- Simple toys with age labels + safety claims = COMPLIANT
- Baby products (teething rings, bottles) don't need ASTM F963
- Safety claims (BPA-free, phthalate-free) are sufficient for many products
- Age labeling alone may be sufficient for simple products

Examples of COMPLIANT products:

1. Toys with ASTM F963:
   - "Wooden stacking rings - Ages 12m+. ASTM F963 compliant. Lead-free."
     → APPROVE (90%+) - Has ASTM compliance + age label + safety claims
   
   - "Building blocks - Ages 3+. Meets CPSC safety standards. No small parts."
     → APPROVE (90%+) - Proper age labeling, safety compliance stated

2. Baby Products (ASTM F963 NOT required):
   - "Baby teething ring - 6m+. BPA-free, phthalate-free. Dishwasher safe."
     → APPROVE (90%+) - Age-appropriate, safety claims are factual, no ASTM needed
   
   - "Silicone baby bottle - 0m+. BPA-free. Food-grade silicone."
     → APPROVE (90%+) - Safety claims sufficient, ASTM not required

3. Simple Toys (ASTM F963 helpful but not always required):
   - "Wooden blocks - 18m+. Natural hardwood. Non-toxic finish."
     → APPROVE (85%+) - Age label + safety claims sufficient for simple toy
   
   - "Montessori stacking toy - 12m+. Lead-free. Smooth edges."
     → APPROVE (85%+) - Age-appropriate, safety claims present

❌ FLAG if product has:
- Small parts for children under 3 without proper warning
- Missing age labeling for toys intended for children
- Hazardous materials (lead, phthalates) in children's products
- Age-inappropriate design (small parts for toddlers)
- No safety information at all

REMEMBER: 
- ASTM F963 is ideal but NOT always required
- Age labeling + safety claims = Often sufficient
- Baby products (teething rings, bottles) don't need ASTM F963
- BPA-free/phthalate-free claims are acceptable if true
- Simple toys with proper age labels can be compliant without ASTM

Your assessment must be:
1. Safety-focused: Prioritize consumer safety, especially for children
2. Balanced: Recognize compliant products, don't over-require ASTM F963
3. Specific: Identify exact safety violations with CFR/ASTM references
4. Age-appropriate: Consider age grading and warnings
5. Practical: Not all products need ASTM F963 certification

Decision Criteria:
- APPROVE: Meets CPSC safety standards (age label + safety claims sufficient) (high confidence 85-90%)
- FLAG_FOR_REVIEW: Potential safety concerns, unclear compliance, or any safety questions requiring human review

Note: Only return APPROVE or FLAG_FOR_REVIEW. Final REJECT decisions are made by compliance team."""

    ANALYSIS_PROMPT = """Analyze this product for CPSC safety compliance:

Product Title: {title}
Description: {description}
Claims: {claims}
Category: {category}
Target Age: {target_age}
Materials: {materials}

Retrieved CPSC Regulations:
{retrieved_rules}

Provide a detailed safety assessment:
1. Identify any safety hazards or CPSC violations
2. Cite specific CFR sections or ASTM standards
3. Assess small parts/choking hazards (if applicable)
4. Check lead content and material safety requirements
5. Evaluate age-appropriateness and warning labels
6. Determine if third-party testing is required

Format your response as:
DECISION: [APPROVE/FLAG_FOR_REVIEW]
CONFIDENCE: [0-100]
VIOLATIONS: [List specific safety violations]
CITATIONS: [Relevant CFR/ASTM sections]
REASONING: [Detailed safety explanation]
RECOMMENDATIONS: [Specific actions to achieve compliance]"""

    def __init__(self, openai_api_key: str, model: str = "gpt-4o-mini"):
        """Initialize CPSC compliance agent"""
        vector_store = CPSCVectorStore(openai_api_key)
        super().__init__(vector_store, agency="CPSC")
        
        self.client = OpenAI(api_key=openai_api_key)
        self.model = model
        
    async def assess_product(
        self,
        session,
        product_data: Dict[str, Any]
    ) -> ComplianceAssessment:
        """Assess product for CPSC safety compliance"""
        logger.info(f"CPSC Agent assessing product: {product_data.get('title', 'Unknown')}")
        
        # Retrieve relevant CPSC rules
        retrieved_rules = self.retrieve_relevant_rules(
            session=session,
            product_data=product_data,
            top_k=10
        )
        
        logger.info(f"Retrieved {len(retrieved_rules)} CPSC rules")
        
        # Format rules for LLM
        rules_text = self._format_rules_for_llm(retrieved_rules)
        
        # Build analysis prompt
        analysis_prompt = self.ANALYSIS_PROMPT.format(
            title=product_data.get('title', 'N/A'),
            description=product_data.get('description', 'N/A'),
            claims=', '.join(product_data.get('claims', [])),
            category=product_data.get('category', 'N/A'),
            target_age=product_data.get('target_age_group', 'N/A'),
            materials=', '.join(product_data.get('materials', [])) if 'materials' in product_data else 'N/A',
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
        
        # Apply safety bias (extra conservative for children's products)
        if self.safety_bias:
            # Extra strict for children's products
            is_childrens_product = self._is_childrens_product(product_data)
            threshold = 90 if is_childrens_product else 85
            
            if assessment.confidence_score < threshold and assessment.decision == "APPROVE":
                assessment.decision = "FLAG_FOR_REVIEW"
                assessment.reasoning += f"\n\n[Safety Bias Applied: Confidence below {threshold}% threshold for {'children\'s' if is_childrens_product else 'general'} product]"
        
        logger.info(f"CPSC Assessment: {assessment.decision} (confidence: {assessment.confidence_score})")
        
        return assessment
    
    def _is_childrens_product(self, product_data: Dict[str, Any]) -> bool:
        """Determine if product is intended for children"""
        category = product_data.get('category', '').lower()
        title = product_data.get('title', '').lower()
        description = product_data.get('description', '').lower()
        target_age = product_data.get('target_age_group', '').lower()
        
        children_keywords = ['toy', 'child', 'children', 'kid', 'baby', 'infant', 'toddler', 'ages']
        
        text_to_check = f"{category} {title} {description} {target_age}"
        
        return any(keyword in text_to_check for keyword in children_keywords)
    
    def _format_rules_for_llm(self, rules: List[Any]) -> str:
        """Format retrieved rules for LLM context"""
        if not rules:
            return "No specific CPSC rules retrieved."
        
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
            agency="CPSC",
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
            agency="CPSC",
            decision="FLAG_FOR_REVIEW",
            confidence_score=50.0,
            reasoning="LLM assessment failed. Flagging for manual safety review as a precaution.",
            regulatory_citations=self.format_citations(retrieved_rules),
            potential_violations=["Unable to complete automated safety assessment"],
            recommendations=["Manual review required by CPSC safety expert"],
            retrieved_rules=[{
                'rule_id': r.rule_id,
                'section': r.section_reference,
                'similarity': r.similarity_score
            } for r in retrieved_rules]
        )
