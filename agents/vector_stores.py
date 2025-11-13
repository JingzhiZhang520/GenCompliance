#!/usr/bin/env python3
"""
Agent-Specific Vector Stores
Specialized retrieval systems for FDA, CPSC, and FTC compliance agents
Implements hybrid search combining vector similarity and keyword matching
"""

import logging
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from abc import ABC, abstractmethod

from data_processing.similarity_search import SimilaritySearch, SearchResult

logger = logging.getLogger(__name__)


@dataclass
class AgentSearchConfig:
    """Configuration for agent-specific search"""
    agency: str
    default_top_k: int = 10
    min_similarity: float = 0.5
    vector_weight: float = 0.7
    keyword_weight: float = 0.3
    category_keywords: Dict[str, List[str]] = None


class BaseAgentVectorStore(ABC):
    """Base class for agent-specific vector stores"""
    
    def __init__(self, openai_api_key: str, config: AgentSearchConfig):
        self.config = config
        self.similarity_search = SimilaritySearch(openai_api_key)
        self.agency = config.agency
        
    @abstractmethod
    def get_category_keywords(self, category: str) -> List[str]:
        """Get agency-specific keywords for a category"""
        pass
    
    def search(
        self,
        session,
        query: str,
        top_k: Optional[int] = None,
        category: Optional[str] = None,
        use_hybrid: bool = True
    ) -> List[SearchResult]:
        """
        Search for relevant rules in this agent's domain
        
        Args:
            session: Database session
            query: Search query
            top_k: Number of results (uses default if None)
            category: Optional category filter
            use_hybrid: Use hybrid search (vector + keyword)
            
        Returns:
            List of SearchResult objects
        """
        top_k = top_k or self.config.default_top_k
        
        if use_hybrid:
            # Get category-specific keywords
            keywords = self.get_category_keywords(category) if category else None
            
            return self.similarity_search.hybrid_search(
                session=session,
                query=query,
                keywords=keywords,
                top_k=top_k,
                agency_filter=self.agency,
                vector_weight=self.config.vector_weight,
                keyword_weight=self.config.keyword_weight
            )
        else:
            return self.similarity_search.search_similar_rules(
                session=session,
                query=query,
                top_k=top_k,
                agency_filter=self.agency,
                category_filter=category,
                min_similarity=self.config.min_similarity
            )
    
    def search_by_product(
        self,
        session,
        product_data: Dict[str, Any],
        top_k: Optional[int] = None
    ) -> List[SearchResult]:
        """
        Search for rules relevant to a specific product
        
        Args:
            session: Database session
            product_data: Product information dict
            top_k: Number of results
            
        Returns:
            List of SearchResult objects
        """
        # Build comprehensive query from product data
        query_parts = []
        
        if 'title' in product_data:
            query_parts.append(product_data['title'])
        
        if 'description' in product_data:
            query_parts.append(product_data['description'])
        
        if 'claims' in product_data and product_data['claims']:
            query_parts.extend(product_data['claims'])
        
        if 'category' in product_data:
            query_parts.append(f"Category: {product_data['category']}")
        
        query = " ".join(query_parts)
        category = product_data.get('category')
        
        return self.search(
            session=session,
            query=query,
            top_k=top_k,
            category=category,
            use_hybrid=True
        )
    
    def get_statistics(self, session) -> Dict[str, Any]:
        """Get statistics about this agent's rule database"""
        from database.models import ComplianceRule, AgencyType
        
        # Count total rules
        total_rules = session.query(ComplianceRule).filter(
            ComplianceRule.agency == AgencyType[self.agency]
        ).count()
        
        # Count rules with embeddings
        rules_with_embeddings = session.query(ComplianceRule).filter(
            ComplianceRule.agency == AgencyType[self.agency],
            ComplianceRule.embedding_json.isnot(None)
        ).count()
        
        # Get category breakdown
        from sqlalchemy import func
        category_counts = session.query(
            ComplianceRule.category,
            func.count(ComplianceRule.id)
        ).filter(
            ComplianceRule.agency == AgencyType[self.agency]
        ).group_by(ComplianceRule.category).all()
        
        return {
            'agency': self.agency,
            'total_rules': total_rules,
            'rules_with_embeddings': rules_with_embeddings,
            'embedding_coverage': rules_with_embeddings / total_rules if total_rules > 0 else 0,
            'categories': {cat: count for cat, count in category_counts if cat}
        }


class FDAVectorStore(BaseAgentVectorStore):
    """FDA-specific vector store for food, drug, and health claims compliance"""
    
    # FDA-specific category keywords
    CATEGORY_KEYWORDS = {
        'food_labeling': [
            'nutrition facts', 'serving size', 'calories', 'ingredients',
            'allergen', 'label', 'packaging', 'net weight', 'FDA'
        ],
        'health_claims': [
            'health claim', 'disease', 'treatment', 'cure', 'prevent',
            'reduce risk', 'scientific evidence', 'authorized claim'
        ],
        'nutrient_content': [
            'low fat', 'high fiber', 'sugar free', 'reduced sodium',
            'good source', 'excellent source', 'nutrient content claim'
        ],
        'structure_function': [
            'supports', 'maintains', 'promotes', 'helps', 'structure function',
            'dietary supplement', 'disclaimer'
        ],
        'allergens': [
            'milk', 'eggs', 'fish', 'shellfish', 'tree nuts', 'peanuts',
            'wheat', 'soybeans', 'allergen', 'contains', 'may contain'
        ]
    }
    
    def __init__(self, openai_api_key: str):
        config = AgentSearchConfig(
            agency='FDA',
            default_top_k=10,
            min_similarity=0.5,
            vector_weight=0.7,
            keyword_weight=0.3
        )
        super().__init__(openai_api_key, config)
    
    def get_category_keywords(self, category: str) -> List[str]:
        """Get FDA-specific keywords for a category"""
        return self.CATEGORY_KEYWORDS.get(category, [])
    
    def search_food_product(
        self,
        session,
        product_data: Dict[str, Any],
        top_k: int = 10
    ) -> List[SearchResult]:
        """Specialized search for food products"""
        # Add FDA-specific context
        enhanced_data = product_data.copy()
        
        # Add food-specific keywords to boost relevance
        food_keywords = ['food', 'nutrition', 'ingredients', 'dietary']
        if 'claims' in enhanced_data:
            enhanced_data['claims'] = enhanced_data['claims'] + food_keywords
        else:
            enhanced_data['claims'] = food_keywords
        
        return self.search_by_product(session, enhanced_data, top_k)
    
    def search_supplement_product(
        self,
        session,
        product_data: Dict[str, Any],
        top_k: int = 10
    ) -> List[SearchResult]:
        """Specialized search for dietary supplements"""
        enhanced_data = product_data.copy()
        
        # Add supplement-specific keywords
        supplement_keywords = ['dietary supplement', 'vitamin', 'mineral', 'herb']
        if 'claims' in enhanced_data:
            enhanced_data['claims'] = enhanced_data['claims'] + supplement_keywords
        else:
            enhanced_data['claims'] = supplement_keywords
        
        return self.search_by_product(session, enhanced_data, top_k)


class CPSCVectorStore(BaseAgentVectorStore):
    """CPSC-specific vector store for product safety compliance"""
    
    # CPSC-specific category keywords
    CATEGORY_KEYWORDS = {
        'toy_safety': [
            'toy', 'children', 'small parts', 'choking hazard', 'age grading',
            'ASTM F963', 'toy safety', 'play', 'child'
        ],
        'childrens_products': [
            'children', 'child', 'kids', 'infant', 'toddler', 'baby',
            'age 12', 'intended for children', 'CPSIA'
        ],
        'lead_content': [
            'lead', 'lead content', 'paint', 'surface coating', 'ppm',
            'lead testing', 'heavy metals', '100 ppm'
        ],
        'small_parts': [
            'small parts', 'choking', 'cylinder', 'test fixture',
            'age 3', 'small ball', 'marble'
        ],
        'flammability': [
            'flammable', 'fire', 'flame', 'ignition', 'burn',
            'textile', 'clothing', '16 CFR 1610'
        ],
        'third_party_testing': [
            'testing', 'certification', 'third party', 'accredited',
            'laboratory', 'CPC', 'certificate'
        ]
    }
    
    def __init__(self, openai_api_key: str):
        config = AgentSearchConfig(
            agency='CPSC',
            default_top_k=10,
            min_similarity=0.5,
            vector_weight=0.7,
            keyword_weight=0.3
        )
        super().__init__(openai_api_key, config)
    
    def get_category_keywords(self, category: str) -> List[str]:
        """Get CPSC-specific keywords for a category"""
        return self.CATEGORY_KEYWORDS.get(category, [])
    
    def search_childrens_product(
        self,
        session,
        product_data: Dict[str, Any],
        age_group: Optional[str] = None,
        top_k: int = 10
    ) -> List[SearchResult]:
        """Specialized search for children's products"""
        enhanced_data = product_data.copy()
        
        # Add children's product keywords
        keywords = ['children', 'child safety', 'CPSC', 'CPSIA']
        
        if age_group:
            keywords.append(age_group)
        
        if 'claims' in enhanced_data:
            enhanced_data['claims'] = enhanced_data['claims'] + keywords
        else:
            enhanced_data['claims'] = keywords
        
        return self.search_by_product(session, enhanced_data, top_k)
    
    def search_toy_product(
        self,
        session,
        product_data: Dict[str, Any],
        top_k: int = 10
    ) -> List[SearchResult]:
        """Specialized search for toys"""
        enhanced_data = product_data.copy()
        
        # Add toy-specific keywords
        toy_keywords = ['toy', 'play', 'ASTM F963', 'toy safety standard']
        if 'claims' in enhanced_data:
            enhanced_data['claims'] = enhanced_data['claims'] + toy_keywords
        else:
            enhanced_data['claims'] = toy_keywords
        
        return self.search_by_product(session, enhanced_data, top_k)


class FTCVectorStore(BaseAgentVectorStore):
    """FTC-specific vector store for advertising and marketing compliance"""
    
    # FTC-specific category keywords
    CATEGORY_KEYWORDS = {
        'advertising_claims': [
            'advertising', 'marketing', 'claim', 'substantiation',
            'evidence', 'truthful', 'deceptive', 'misleading'
        ],
        'endorsements': [
            'endorsement', 'testimonial', 'review', 'influencer',
            'disclosure', 'material connection', 'sponsored'
        ],
        'health_claims': [
            'health claim', 'disease', 'treatment', 'cure', 'efficacy',
            'clinical study', 'scientific evidence', 'competent and reliable'
        ],
        'dietary_supplements': [
            'dietary supplement', 'weight loss', 'performance', 'benefit',
            'disclaimer', 'FDA approved', 'clinically proven'
        ],
        'made_in_usa': [
            'made in USA', 'American made', 'manufactured', 'assembled',
            'all or virtually all', 'country of origin'
        ],
        'environmental': [
            'green', 'eco-friendly', 'sustainable', 'recyclable',
            'biodegradable', 'environmental', 'carbon neutral'
        ],
        'pricing': [
            'free', 'discount', 'sale', 'regular price', 'savings',
            'comparison', 'was/now', 'pricing'
        ]
    }
    
    def __init__(self, openai_api_key: str):
        config = AgentSearchConfig(
            agency='FTC',
            default_top_k=10,
            min_similarity=0.5,
            vector_weight=0.7,
            keyword_weight=0.3
        )
        super().__init__(openai_api_key, config)
    
    def get_category_keywords(self, category: str) -> List[str]:
        """Get FTC-specific keywords for a category"""
        return self.CATEGORY_KEYWORDS.get(category, [])
    
    def search_advertising_claims(
        self,
        session,
        claims: List[str],
        product_category: Optional[str] = None,
        top_k: int = 10
    ) -> List[SearchResult]:
        """Specialized search for advertising claims"""
        # Build query from claims
        query = " ".join(claims)
        
        if product_category:
            query += f" {product_category}"
        
        # Add FTC-specific keywords
        keywords = ['advertising', 'marketing', 'claim', 'substantiation', 'FTC']
        
        return self.similarity_search.hybrid_search(
            session=session,
            query=query,
            keywords=keywords,
            top_k=top_k,
            agency_filter=self.agency,
            vector_weight=self.config.vector_weight,
            keyword_weight=self.config.keyword_weight
        )
    
    def search_endorsement_rules(
        self,
        session,
        endorsement_type: str,
        top_k: int = 10
    ) -> List[SearchResult]:
        """Specialized search for endorsement and testimonial rules"""
        query = f"endorsement testimonial {endorsement_type}"
        keywords = ['endorsement', 'testimonial', 'disclosure', '16 CFR 255']
        
        return self.similarity_search.hybrid_search(
            session=session,
            query=query,
            keywords=keywords,
            top_k=top_k,
            agency_filter=self.agency,
            vector_weight=self.config.vector_weight,
            keyword_weight=self.config.keyword_weight
        )


class MultiAgentVectorStore:
    """Coordinator for all agent-specific vector stores"""
    
    def __init__(self, openai_api_key: str):
        self.fda_store = FDAVectorStore(openai_api_key)
        self.cpsc_store = CPSCVectorStore(openai_api_key)
        self.ftc_store = FTCVectorStore(openai_api_key)
        
        self.stores = {
            'FDA': self.fda_store,
            'CPSC': self.cpsc_store,
            'FTC': self.ftc_store
        }
    
    def get_store(self, agency: str) -> BaseAgentVectorStore:
        """Get vector store for specific agency"""
        return self.stores.get(agency)
    
    def search_all_agents(
        self,
        session,
        product_data: Dict[str, Any],
        top_k_per_agent: int = 5
    ) -> Dict[str, List[SearchResult]]:
        """
        Search across all agent vector stores
        
        Args:
            session: Database session
            product_data: Product information
            top_k_per_agent: Number of results per agent
            
        Returns:
            Dictionary mapping agency names to search results
        """
        results = {}
        
        for agency, store in self.stores.items():
            logger.info(f"Searching {agency} vector store...")
            try:
                agent_results = store.search_by_product(
                    session=session,
                    product_data=product_data,
                    top_k=top_k_per_agent
                )
                results[agency] = agent_results
                logger.info(f"Found {len(agent_results)} rules from {agency}")
            except Exception as e:
                logger.error(f"Error searching {agency} store: {e}")
                results[agency] = []
        
        return results
    
    def get_all_statistics(self, session) -> Dict[str, Dict[str, Any]]:
        """Get statistics for all agent vector stores"""
        stats = {}
        
        for agency, store in self.stores.items():
            try:
                stats[agency] = store.get_statistics(session)
            except Exception as e:
                logger.error(f"Error getting stats for {agency}: {e}")
                stats[agency] = {'error': str(e)}
        
        return stats
