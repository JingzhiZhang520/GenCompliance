#!/usr/bin/env python3
"""
Embedding Generation Script
Generate and store embeddings for all compliance rules in the database
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv
import logging

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Load environment variables
load_dotenv(project_root / '.env')

from data_processing.embeddings import EmbeddingGenerator
from database.connection import get_database_manager
from database.models import ComplianceRule

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def generate_all_embeddings():
    """Generate embeddings for all compliance rules"""
    
    print("🔄 Starting Embedding Generation")
    print("=" * 40)
    
    # Check prerequisites
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("❌ OpenAI API key not found")
        return False
    
    # Initialize components
    embedding_gen = EmbeddingGenerator(api_key=api_key)
    db = get_database_manager()
    
    # Get all compliance rules
    with db.session_scope() as session:
        rules = session.query(ComplianceRule).filter(
            ComplianceRule.validated == True,
            ComplianceRule.embedding_id.is_(None)
        ).all()
        
        if not rules:
            print("⚠️  No rules found that need embeddings")
            return True
        
        print(f"📝 Found {len(rules)} rules to process")
        
        # Generate embeddings in batches
        batch_size = 50
        total_processed = 0
        
        for i in range(0, len(rules), batch_size):
            batch = rules[i:i + batch_size]
            print(f"\n🔄 Processing batch {i//batch_size + 1} ({len(batch)} rules)")
            
            try:
                # Generate embeddings for batch
                embeddings = embedding_gen.generate_batch_embeddings([
                    rule.rule_text for rule in batch
                ])
                
                # Store embeddings
                for rule, embedding_id in zip(batch, embeddings):
                    rule.embedding_id = embedding_id
                    rule.embedding_model = embedding_gen.model_name
                
                session.commit()
                total_processed += len(batch)
                print(f"   ✅ Processed {len(batch)} rules")
                
            except Exception as e:
                print(f"   ❌ Error processing batch: {e}")
                logger.exception("Batch processing failed")
                session.rollback()
                continue
        
        print(f"\n🎉 Embedding generation complete!")
        print(f"✅ Processed {total_processed} rules")
        
        return total_processed > 0

if __name__ == "__main__":
    success = generate_all_embeddings()
    sys.exit(0 if success else 1)