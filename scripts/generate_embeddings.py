#!/usr/bin/env python3
"""
Embedding Generation Script
Generate and store embeddings for all 859 compliance rules using OpenAI
Stores embeddings in JSON format for similarity search
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv
import logging
import json
from datetime import datetime
from openai import OpenAI
import time

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Load environment variables
load_dotenv(project_root / '.env')

from database.connection import get_database_manager
from database.models import ComplianceRule, AgencyType

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class EmbeddingGenerator:
    """Generate embeddings using OpenAI API"""
    
    def __init__(self, api_key: str, model: str = "text-embedding-3-small"):
        self.client = OpenAI(api_key=api_key)
        self.model = model
        self.dimension = 1536  # text-embedding-3-small dimensions
        
    def generate_embedding(self, text: str) -> list:
        """Generate embedding for a single text"""
        try:
            response = self.client.embeddings.create(
                model=self.model,
                input=text
            )
            return response.data[0].embedding
        except Exception as e:
            logger.error(f"Error generating embedding: {e}")
            raise
    
    def generate_batch_embeddings(self, texts: list) -> list:
        """Generate embeddings for multiple texts"""
        try:
            response = self.client.embeddings.create(
                model=self.model,
                input=texts
            )
            return [data.embedding for data in response.data]
        except Exception as e:
            logger.error(f"Error generating batch embeddings: {e}")
            raise

def generate_all_embeddings():
    """Generate embeddings for all 859 compliance rules"""
    
    print("🚀 Phase 2: Embedding Generation for Multi-Agent System")
    print("=" * 70)
    print("📊 Generating embeddings for all 859 compliance rules")
    print("🤖 Using OpenAI text-embedding-3-small (1536 dimensions)")
    print("=" * 70)
    
    # Check prerequisites
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("❌ OpenAI API key not found in .env file")
        return False
    
    # Initialize components
    print("\n🔧 Initializing embedding generator...")
    embedding_gen = EmbeddingGenerator(api_key=api_key)
    db = get_database_manager()
    
    start_time = datetime.now()
    
    # Get all compliance rules that need embeddings
    with db.session_scope() as session:
        # Check for rules without embeddings
        rules = session.query(ComplianceRule).filter(
            ComplianceRule.embedding_json.is_(None)
        ).all()
        
        if not rules:
            print("✅ All rules already have embeddings!")
            # Show statistics
            total_rules = session.query(ComplianceRule).count()
            print(f"📊 Total rules with embeddings: {total_rules}")
            return True
        
        print(f"\n📝 Found {len(rules)} rules that need embeddings")
        
        # Show agency breakdown
        agency_counts = {}
        for rule in rules:
            agency = rule.agency.value
            agency_counts[agency] = agency_counts.get(agency, 0) + 1
        
        print(f"\n📊 Agency Breakdown:")
        for agency, count in agency_counts.items():
            print(f"   {agency}: {count} rules")
        
        # Generate embeddings in batches
        batch_size = 100  # OpenAI allows up to 2048 inputs per request
        total_processed = 0
        total_cost_estimate = 0.0
        
        print(f"\n🔄 Processing in batches of {batch_size}...")
        
        for i in range(0, len(rules), batch_size):
            batch = rules[i:i + batch_size]
            batch_num = i // batch_size + 1
            total_batches = (len(rules) + batch_size - 1) // batch_size
            
            print(f"\n📦 Batch {batch_num}/{total_batches} ({len(batch)} rules)")
            
            try:
                # Prepare texts for embedding
                texts = []
                for rule in batch:
                    # Combine rule text with metadata for better embeddings
                    text = f"{rule.rule_summary or rule.rule_text}\n"
                    if rule.category:
                        text += f"Category: {rule.category}\n"
                    if rule.section_reference:
                        text += f"Section: {rule.section_reference}\n"
                    texts.append(text.strip())
                
                # Generate embeddings
                print(f"   🤖 Generating embeddings...")
                embeddings = embedding_gen.generate_batch_embeddings(texts)
                
                # Store embeddings in database
                print(f"   💾 Storing embeddings...")
                for rule, embedding in zip(batch, embeddings):
                    rule.embedding_json = json.dumps(embedding)
                    rule.embedding_model = embedding_gen.model
                
                session.commit()
                total_processed += len(batch)
                
                # Estimate cost (text-embedding-3-small: $0.02 per 1M tokens, ~750 tokens per rule)
                tokens_estimate = len(batch) * 750
                cost_estimate = (tokens_estimate / 1_000_000) * 0.02
                total_cost_estimate += cost_estimate
                
                print(f"   ✅ Processed {len(batch)} rules (est. cost: ${cost_estimate:.4f})")
                
                # Rate limiting - be nice to OpenAI API
                if i + batch_size < len(rules):
                    time.sleep(1)  # 1 second between batches
                
            except Exception as e:
                print(f"   ❌ Error processing batch: {e}")
                logger.exception("Batch processing failed")
                session.rollback()
                continue
        
        end_time = datetime.now()
        processing_time = (end_time - start_time).total_seconds()
        
        print(f"\n{'='*70}")
        print(f"🎉 EMBEDDING GENERATION COMPLETE!")
        print(f"{'='*70}")
        print(f"✅ Successfully processed: {total_processed}/{len(rules)} rules")
        print(f"⏱️  Processing time: {processing_time:.1f} seconds")
        print(f"💰 Estimated cost: ${total_cost_estimate:.4f}")
        print(f"📊 Average time per rule: {processing_time/total_processed:.2f}s")
        print(f"{'='*70}")
        
        # Verify embeddings
        print(f"\n🔍 Verifying embeddings...")
        rules_with_embeddings = session.query(ComplianceRule).filter(
            ComplianceRule.embedding_json.isnot(None)
        ).count()
        
        total_rules = session.query(ComplianceRule).count()
        
        print(f"✅ Rules with embeddings: {rules_with_embeddings}/{total_rules}")
        
        if rules_with_embeddings == total_rules:
            print(f"🎯 ALL RULES NOW HAVE EMBEDDINGS!")
            print(f"\n🚀 Ready for Phase 2.1: Similarity Search Implementation")
        
        return total_processed > 0

def main():
    """Main execution function"""
    
    try:
        success = generate_all_embeddings()
        
        if success:
            print(f"\n📋 Next Steps:")
            print(f"   1. Implement similarity search functionality")
            print(f"   2. Test vector search with sample queries")
            print(f"   3. Build RAG retrieval system")
            return 0
        else:
            return 1
            
    except KeyboardInterrupt:
        print(f"\n⚠️  Process interrupted by user")
        return 1
    except Exception as e:
        logger.error(f"Embedding generation failed: {e}")
        print(f"\n❌ Embedding generation failed: {e}")
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)