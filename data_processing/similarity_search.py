#!/usr/bin/env python3
"""
Similarity Search System
Implements vector similarity search for finding relevant compliance rules
Uses cosine similarity with JSON-stored embeddings
"""

import json
import numpy as np
from typing import List, Dict, Any, Tuple
from dataclasses import dataclass
import logging
from openai import OpenAI

logger = logging.getLogger(__name__)

@dataclass
class SearchResult:
    """Result from similarity search"""
    rule_id: str
    rule_text: str
    rule_summary: str
    section_reference: str
    agency: str
    category: str
    subcategory: str
    similarity_score: float
    page_number: int
    conditions: List[str]
    violations: List[str]
    enforcement_details: str
    severity_level: str

class SimilaritySearch:
    """Vector similarity search for compliance rules"""
    
    def __init__(self, openai_api_key: str, model: str = "text-embedding-3-small"):
        self.client = OpenAI(api_key=openai_api_key)
        self.model = model
        
    def generate_query_embedding(self, query: str, max_retries: int = 3) -> np.ndarray:
        """Generate embedding for search query with retry logic"""
        import time
        
        for attempt in range(max_retries):
            try:
                response = self.client.embeddings.create(
                    model=self.model,
                    input=query
                )
                return np.array(response.data[0].embedding)
            except Exception as e:
                if attempt < max_retries - 1:
                    wait_time = (attempt + 1) * 2  # Exponential backoff: 2s, 4s, 6s
                    logger.warning(f"Attempt {attempt + 1} failed, retrying in {wait_time}s: {e}")
                    time.sleep(wait_time)
                else:
                    logger.error(f"Error generating query embedding after {max_retries} attempts: {e}")
                    raise
    
    def cosine_similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """Calculate cosine similarity between two vectors"""
        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return dot_product / (norm1 * norm2)
    
    def search_similar_rules(
        self,
        session,
        query: str,
        top_k: int = 10,
        agency_filter: str = None,
        category_filter: str = None,
        min_similarity: float = 0.5
    ) -> List[SearchResult]:
        """
        Search for similar compliance rules using vector similarity
        
        Args:
            session: Database session
            query: Search query text
            top_k: Number of top results to return
            agency_filter: Filter by agency (FDA, CPSC, FTC)
            category_filter: Filter by category
            min_similarity: Minimum similarity threshold
            
        Returns:
            List of SearchResult objects sorted by similarity
        """
        from database.models import ComplianceRule, AgencyType
        
        # Generate query embedding
        logger.info(f"Generating embedding for query: {query[:100]}...")
        query_embedding = self.generate_query_embedding(query)
        
        # Build database query with filters
        db_query = session.query(ComplianceRule).filter(
            ComplianceRule.embedding_json.isnot(None)
        )
        
        if agency_filter:
            db_query = db_query.filter(
                ComplianceRule.agency == AgencyType[agency_filter]
            )
        
        if category_filter:
            db_query = db_query.filter(
                ComplianceRule.category == category_filter
            )
        
        # Get all rules with embeddings
        rules = db_query.all()
        logger.info(f"Searching through {len(rules)} rules...")
        
        # Calculate similarities
        results = []
        for rule in rules:
            try:
                # Parse embedding from JSON
                rule_embedding = np.array(json.loads(rule.embedding_json))
                
                # Calculate cosine similarity
                similarity = self.cosine_similarity(query_embedding, rule_embedding)
                
                # Filter by minimum similarity
                if similarity >= min_similarity:
                    results.append(SearchResult(
                        rule_id=str(rule.id),
                        rule_text=rule.rule_text,
                        rule_summary=rule.rule_summary or rule.rule_text[:200],
                        section_reference=rule.section_reference or "N/A",
                        agency=rule.agency.value,
                        category=rule.category or "N/A",
                        subcategory=rule.subcategory or "N/A",
                        similarity_score=float(similarity),
                        page_number=rule.page_number or 0,
                        conditions=rule.conditions or [],
                        violations=rule.violations or [],
                        enforcement_details=rule.enforcement_details or "",
                        severity_level=rule.severity_level or "MEDIUM"
                    ))
            except Exception as e:
                logger.warning(f"Error processing rule {rule.id}: {e}")
                continue
        
        # Sort by similarity score (descending)
        results.sort(key=lambda x: x.similarity_score, reverse=True)
        
        # Return top k results
        top_results = results[:top_k]
        
        logger.info(f"Found {len(top_results)} relevant rules (min similarity: {min_similarity})")
        
        return top_results
    
    def hybrid_search(
        self,
        session,
        query: str,
        keywords: List[str] = None,
        top_k: int = 10,
        agency_filter: str = None,
        vector_weight: float = 0.7,
        keyword_weight: float = 0.3
    ) -> List[SearchResult]:
        """
        Hybrid search combining vector similarity and keyword matching
        
        Args:
            session: Database session
            query: Search query text
            keywords: Additional keywords to boost
            top_k: Number of results to return
            agency_filter: Filter by agency
            vector_weight: Weight for vector similarity (0-1)
            keyword_weight: Weight for keyword matching (0-1)
            
        Returns:
            List of SearchResult objects with combined scores
        """
        from database.models import ComplianceRule, AgencyType
        
        # Get vector similarity results
        vector_results = self.search_similar_rules(
            session=session,
            query=query,
            top_k=top_k * 2,  # Get more results for reranking
            agency_filter=agency_filter,
            min_similarity=0.3  # Lower threshold for hybrid
        )
        
        # If no keywords provided, extract from query
        if keywords is None:
            keywords = query.lower().split()
        else:
            keywords = [k.lower() for k in keywords]
        
        # Calculate keyword scores
        for result in vector_results:
            keyword_score = 0.0
            text_to_search = (
                result.rule_text.lower() + " " +
                result.rule_summary.lower() + " " +
                result.category.lower()
            )
            
            # Count keyword matches
            for keyword in keywords:
                if keyword in text_to_search:
                    keyword_score += 1.0
            
            # Normalize keyword score
            if keywords:
                keyword_score = keyword_score / len(keywords)
            
            # Combine scores
            result.similarity_score = (
                vector_weight * result.similarity_score +
                keyword_weight * keyword_score
            )
        
        # Re-sort by combined score
        vector_results.sort(key=lambda x: x.similarity_score, reverse=True)
        
        return vector_results[:top_k]
    
    def search_by_product(
        self,
        session,
        product_title: str,
        product_description: str,
        product_claims: List[str] = None,
        product_category: str = None,
        top_k: int = 10
    ) -> Dict[str, List[SearchResult]]:
        """
        Search for relevant rules for a product listing
        Returns results grouped by agency
        
        Args:
            session: Database session
            product_title: Product title
            product_description: Product description
            product_claims: Marketing claims
            product_category: Product category
            top_k: Number of results per agency
            
        Returns:
            Dictionary with agency names as keys and search results as values
        """
        # Combine product information into search query
        query_parts = [product_title, product_description]
        
        if product_claims:
            query_parts.extend(product_claims)
        
        if product_category:
            query_parts.append(f"Category: {product_category}")
        
        query = " ".join(query_parts)
        
        # Search each agency
        results_by_agency = {}
        
        for agency in ['FDA', 'CPSC', 'FTC']:
            logger.info(f"Searching {agency} rules for product...")
            
            agency_results = self.search_similar_rules(
                session=session,
                query=query,
                top_k=top_k,
                agency_filter=agency,
                min_similarity=0.4  # Moderate threshold for product search
            )
            
            results_by_agency[agency] = agency_results
        
        return results_by_agency

class RetrievalEngine:
    """High-level retrieval engine for RAG system"""
    
    def __init__(self, openai_api_key: str):
        self.similarity_search = SimilaritySearch(openai_api_key)
    
    def retrieve_relevant_rules(
        self,
        session,
        product_data: Dict[str, Any],
        rules_per_agency: int = 5
    ) -> Dict[str, Any]:
        """
        Retrieve relevant compliance rules for a product
        
        Args:
            session: Database session
            product_data: Dictionary with product information
            rules_per_agency: Number of rules to retrieve per agency
            
        Returns:
            Dictionary with retrieved rules and metadata
        """
        # Extract product information
        title = product_data.get('title', '')
        description = product_data.get('description', '')
        claims = product_data.get('claims', [])
        category = product_data.get('category', '')
        
        # Search for relevant rules
        results_by_agency = self.similarity_search.search_by_product(
            session=session,
            product_title=title,
            product_description=description,
            product_claims=claims,
            product_category=category,
            top_k=rules_per_agency
        )
        
        # Calculate statistics
        total_rules = sum(len(rules) for rules in results_by_agency.values())
        avg_similarity = 0.0
        
        if total_rules > 0:
            all_scores = [
                rule.similarity_score 
                for rules in results_by_agency.values() 
                for rule in rules
            ]
            avg_similarity = sum(all_scores) / len(all_scores)
        
        return {
            'product': {
                'title': title,
                'category': category
            },
            'retrieved_rules': results_by_agency,
            'statistics': {
                'total_rules_retrieved': total_rules,
                'average_similarity': avg_similarity,
                'rules_per_agency': {
                    agency: len(rules) 
                    for agency, rules in results_by_agency.items()
                }
            }
        }
