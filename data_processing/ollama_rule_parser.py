"""
Ollama-based Compliance Rule Parser
Uses local Llama 3.1 8B model to extract structured compliance rules from regulatory text
"""

import json
import re
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
import ollama
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

@dataclass
class ExtractedRule:
    """Structured representation of an extracted compliance rule"""
    rule_text: str
    rule_summary: str
    section_reference: str
    page_number: Optional[int]
    conditions: List[str]
    violations: List[str]
    enforcement_details: str
    category: str
    subcategory: str
    severity_level: str
    confidence_score: float
    source_text_quote: str  # Exact quote from document for validation
    extraction_notes: str

class OllamaRuleParser:
    """Extracts compliance rules from regulatory documents using local Ollama models"""
    
    def __init__(self, model: str = "llama3.1:8b"):
        self.model = model
        self.max_tokens_per_chunk = 2000  # Smaller chunks for local model
        
        # Test connection to Ollama
        try:
            ollama.list()
            logger.info(f"Connected to Ollama, using model: {model}")
        except Exception as e:
            logger.error(f"Failed to connect to Ollama: {e}")
            raise
        
    def extract_rules_from_document(self, 
                                  document_text: str, 
                                  document_name: str,
                                  agency: str) -> List[ExtractedRule]:
        """Extract compliance rules from a complete document"""
        
        logger.info(f"Starting rule extraction from {document_name} ({agency}) using Ollama")
        
        # Step 1: Chunk the document intelligently
        chunks = self._chunk_document(document_text, document_name)
        logger.info(f"Document split into {len(chunks)} chunks")
        
        # Step 2: Extract rules from each chunk
        all_rules = []
        for i, chunk in enumerate(chunks):
            logger.info(f"Processing chunk {i+1}/{len(chunks)}")
            chunk_rules = self._extract_rules_from_chunk(chunk, document_name, agency, i+1)
            all_rules.extend(chunk_rules)
        
        # Step 3: Validate and deduplicate rules
        validated_rules = self._validate_and_deduplicate_rules(all_rules, document_text)
        
        logger.info(f"Extracted {len(validated_rules)} validated rules from {document_name}")
        return validated_rules
    
    def _chunk_document(self, text: str, document_name: str) -> List[Dict[str, Any]]:
        """Intelligently chunk document preserving context"""
        
        # Split by major sections first
        section_patterns = [
            r'\n\s*§\s*\d+\.\d+',  # CFR sections like § 101.9
            r'\n\s*\d+\.\d+\s+[A-Z]',  # Numbered sections like 4.1 GENERAL
            r'\n\s*[A-Z][A-Z\s]{10,}\n',  # ALL CAPS headers
            r'\n\s*Chapter\s+\d+',  # Chapter headers
            r'\n\s*Part\s+\d+',  # Part headers
        ]
        
        chunks = []
        current_chunk = ""
        current_section = "Introduction"
        page_number = 1
        
        lines = text.split('\n')
        
        for line_num, line in enumerate(lines):
            # Detect page breaks
            if re.search(r'Page\s+\d+', line, re.IGNORECASE):
                page_match = re.search(r'Page\s+(\d+)', line, re.IGNORECASE)
                if page_match:
                    page_number = int(page_match.group(1))
                continue
            
            # Detect section headers
            section_match = None
            for pattern in section_patterns:
                if re.match(pattern, line):
                    section_match = line.strip()
                    break
            
            # If we found a new section and current chunk is substantial, save it
            if section_match and len(current_chunk) > 300:
                chunks.append({
                    'text': current_chunk.strip(),
                    'section': current_section,
                    'page_start': max(1, page_number - 1),
                    'page_end': page_number,
                    'chunk_id': len(chunks) + 1
                })
                current_chunk = ""
                current_section = section_match
            
            current_chunk += line + '\n'
            
            # If chunk is getting too large, split it
            if len(current_chunk) > self.max_tokens_per_chunk:
                chunks.append({
                    'text': current_chunk.strip(),
                    'section': current_section,
                    'page_start': max(1, page_number - 1),
                    'page_end': page_number,
                    'chunk_id': len(chunks) + 1
                })
                current_chunk = ""
        
        # Add final chunk
        if current_chunk.strip():
            chunks.append({
                'text': current_chunk.strip(),
                'section': current_section,
                'page_start': page_number,
                'page_end': page_number,
                'chunk_id': len(chunks) + 1
            })
        
        return chunks
    
    def _extract_rules_from_chunk(self, 
                                chunk: Dict[str, Any], 
                                document_name: str, 
                                agency: str,
                                chunk_number: int) -> List[ExtractedRule]:
        """Extract rules from a single chunk using Ollama"""
        
        # Create extraction prompt
        prompt = self._create_extraction_prompt(chunk, document_name, agency)
        
        try:
            response = ollama.chat(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": self._get_system_prompt(agency)
                    },
                    {
                        "role": "user", 
                        "content": prompt
                    }
                ],
                format="json",  # Force JSON output
                options={
                    "temperature": 0.1,  # Very low for consistency
                    "top_p": 0.9,
                    "num_predict": 2000  # Max tokens for response
                }
            )
            
            # Parse response
            response_text = response['message']['content']
            
            # Clean up response if needed
            if not response_text.strip().startswith('{'):
                # Try to extract JSON from response
                json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
                if json_match:
                    response_text = json_match.group(0)
                else:
                    logger.warning(f"No JSON found in response for chunk {chunk_number}")
                    return []
            
            parsed_response = json.loads(response_text)
            
            # Convert to ExtractedRule objects with validation
            rules = []
            for rule_data in parsed_response.get('rules', []):
                try:
                    rule = self._create_extracted_rule(rule_data, chunk, document_name)
                    if self._validate_rule_against_source(rule, chunk['text']):
                        rules.append(rule)
                    else:
                        logger.warning(f"Rule validation failed for chunk {chunk_number}")
                except Exception as e:
                    logger.error(f"Error creating rule from chunk {chunk_number}: {e}")
            
            return rules
            
        except Exception as e:
            logger.error(f"Error extracting rules from chunk {chunk_number}: {e}")
            return []
    
    def _get_system_prompt(self, agency: str) -> str:
        """Get agency-specific system prompt"""
        
        base_prompt = """You are a regulatory compliance expert specializing in extracting precise compliance rules from official government documents. 

CRITICAL RULES:
1. ONLY extract rules that are explicitly stated in the provided text
2. NEVER infer, assume, or create rules that aren't directly written
3. Always include exact quotes from the source text
4. If a section doesn't contain clear compliance rules, return empty rules array
5. Focus on actionable compliance requirements, not general guidance

Your task is to extract structured compliance rules with perfect accuracy."""
        
        agency_specific = {
            "FDA": """
Focus on FDA regulations including:
- Food labeling requirements
- Health claims and substantiation
- Nutrient content claims
- Ingredient listing requirements
- Allergen labeling
- Dietary supplement regulations
""",
            "CPSC": """
Focus on CPSC regulations including:
- Product safety standards
- Children's product requirements
- Toy safety regulations
- Age restrictions and warnings
- Testing and certification requirements
- Hazard warnings and labeling
""",
            "FTC": """
Focus on FTC regulations including:
- Advertising claim substantiation
- Endorsement and testimonial rules
- Environmental marketing claims
- Made in USA claims
- Warranty and guarantee requirements
- Deceptive practice prohibitions
"""
        }
        
        return base_prompt + agency_specific.get(agency, "")
    
    def _create_extraction_prompt(self, chunk: Dict[str, Any], document_name: str, agency: str) -> str:
        """Create detailed extraction prompt for a chunk"""
        
        return f"""
DOCUMENT: {document_name}
AGENCY: {agency}
SECTION: {chunk['section']}
PAGE RANGE: {chunk['page_start']}-{chunk['page_end']}

TEXT TO ANALYZE:
{chunk['text']}

EXTRACT compliance rules from this text following this EXACT JSON schema:

{{
    "rules": [
        {{
            "rule_text": "Complete rule statement as written in document",
            "rule_summary": "Brief 1-sentence summary",
            "section_reference": "Exact section/regulation number (e.g., 21 CFR 101.9)",
            "page_number": {chunk['page_start']},
            "conditions": ["When this rule applies", "Specific conditions"],
            "violations": ["What constitutes a violation", "Prohibited actions"],
            "enforcement_details": "Penalties or enforcement actions mentioned",
            "category": "Main category (e.g., food_labeling, toy_safety, advertising)",
            "subcategory": "Specific subcategory (e.g., health_claims, choking_hazards)",
            "severity_level": "HIGH/MEDIUM/LOW based on penalties mentioned",
            "confidence_score": 0.95,
            "source_text_quote": "EXACT quote from document supporting this rule",
            "extraction_notes": "Any uncertainties or clarifications needed"
        }}
    ]
}}

REQUIREMENTS:
- Only extract rules that are clearly stated as requirements, prohibitions, or standards
- Include exact quotes from the source text for validation
- If no clear compliance rules exist in this section, return empty rules array
- Focus on actionable compliance requirements, not general guidance
"""
    
    def _create_extracted_rule(self, rule_data: Dict[str, Any], chunk: Dict[str, Any], document_name: str) -> ExtractedRule:
        """Create ExtractedRule object from parsed JSON data"""
        
        return ExtractedRule(
            rule_text=rule_data.get('rule_text', ''),
            rule_summary=rule_data.get('rule_summary', ''),
            section_reference=rule_data.get('section_reference', chunk['section']),
            page_number=rule_data.get('page_number', chunk['page_start']),
            conditions=rule_data.get('conditions', []),
            violations=rule_data.get('violations', []),
            enforcement_details=rule_data.get('enforcement_details', ''),
            category=rule_data.get('category', ''),
            subcategory=rule_data.get('subcategory', ''),
            severity_level=rule_data.get('severity_level', 'MEDIUM'),
            confidence_score=float(rule_data.get('confidence_score', 0.8)),
            source_text_quote=rule_data.get('source_text_quote', ''),
            extraction_notes=rule_data.get('extraction_notes', '')
        )
    
    def _validate_rule_against_source(self, rule: ExtractedRule, source_text: str) -> bool:
        """Validate that extracted rule matches source text"""
        
        # Check if source quote exists in the text (with fuzzy matching for formatting issues)
        if rule.source_text_quote:
            # Clean both texts for comparison
            clean_quote = ' '.join(rule.source_text_quote.split())
            clean_source = ' '.join(source_text.split())
            
            # Try exact match first
            if clean_quote not in clean_source:
                # Try partial match (at least 60% of the quote should be found)
                quote_words = clean_quote.split()
                if len(quote_words) > 5:  # Only for substantial quotes
                    found_words = sum(1 for word in quote_words if word in clean_source)
                    match_ratio = found_words / len(quote_words)
                    if match_ratio < 0.6:  # More lenient for local model
                        logger.warning(f"Source quote validation failed - match ratio: {match_ratio:.2f}")
                        return False
                else:
                    logger.warning(f"Source quote not found in text: {rule.source_text_quote[:100]}...")
                    return False
        
        # Check confidence threshold (more lenient for local model)
        if rule.confidence_score < 0.6:
            logger.info(f"Rule below confidence threshold: {rule.confidence_score}")
            return False
        
        # Check for required fields
        if not rule.rule_text or not rule.category:
            logger.warning("Rule missing required fields")
            return False
        
        return True
    
    def _validate_and_deduplicate_rules(self, rules: List[ExtractedRule], full_document: str) -> List[ExtractedRule]:
        """Final validation and deduplication of extracted rules"""
        
        validated_rules = []
        seen_rules = set()
        
        for rule in rules:
            # Create a signature for deduplication
            rule_signature = f"{rule.section_reference}:{rule.rule_summary[:50]}"
            
            if rule_signature in seen_rules:
                logger.info(f"Duplicate rule detected: {rule_signature}")
                continue
            
            # Final validation against full document
            if self._final_validation(rule, full_document):
                validated_rules.append(rule)
                seen_rules.add(rule_signature)
            else:
                logger.warning(f"Rule failed final validation: {rule.rule_summary}")
        
        return validated_rules
    
    def _final_validation(self, rule: ExtractedRule, full_document: str) -> bool:
        """Final validation of rule against complete document"""
        
        # Check for minimum quality standards
        if len(rule.rule_text) < 15:  # Too short to be meaningful
            return False
        
        if rule.confidence_score < 0.6:  # Below confidence threshold (more lenient)
            return False
        
        return True