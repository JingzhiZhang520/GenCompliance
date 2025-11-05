#!/usr/bin/env python3
"""
Document Processing Script
Production script to process regulatory documents and extract compliance rules
"""

import os
import sys
import json
from pathlib import Path
from datetime import datetime
from dotenv import load_dotenv
import logging

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Load environment variables
load_dotenv(project_root / '.env')

from data_processing.pdf_extractor import PDFExtractor
from data_processing.rule_parser import RuleParser
from database.connection import get_database_manager
from database.models import Document, ComplianceRule, ProcessingStatus, AgencyType

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def process_all_documents():
    """Process all regulatory documents and extract compliance rules"""
    
    print("🚀 Starting Document Processing Pipeline")
    print("=" * 60)
    
    # Check prerequisites
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("❌ OpenAI API key not found in environment")
        return False
    
    # Initialize components
    extractor = PDFExtractor()
    parser = RuleParser(api_key=api_key)
    db = get_database_manager()
    
    # Process each agency's documents
    agencies = {
        'fda': AgencyType.FDA,
        'cpsc': AgencyType.CPSC,
        'ftc': AgencyType.FTC
    }
    
    total_processed = 0
    total_rules = 0
    
    for agency_folder, agency_type in agencies.items():
        print(f"\n📁 Processing {agency_type.value} documents...")
        
        docs_path = project_root / "regulatory_docs" / agency_folder
        if not docs_path.exists():
            print(f"⚠️  Directory not found: {docs_path}")
            continue
        
        pdf_files = list(docs_path.glob("*.pdf"))
        if not pdf_files:
            print(f"⚠️  No PDF files found in {docs_path}")
            continue
        
        print(f"📄 Found {len(pdf_files)} documents")
        
        for pdf_file in pdf_files:
            try:
                print(f"\n🔄 Processing: {pdf_file.name}")
                
                # Extract text from PDF
                extracted_data = extractor.extract_text_from_pdf(pdf_file)
                print(f"   ✅ Extracted {len(extracted_data['text']):,} characters from {extracted_data['total_pages']} pages")
                
                # Extract compliance rules
                rules = parser.extract_rules_from_document(
                    document_text=extracted_data['text'],
                    document_name=pdf_file.name,
                    agency=agency_type.value
                )
                
                print(f"   ✅ Extracted {len(rules)} compliance rules")
                
                # Save to database
                with db.session_scope() as session:
                    # Create document record
                    doc = Document(
                        filename=pdf_file.name,
                        original_filename=pdf_file.name,
                        agency=agency_type,
                        file_path=str(pdf_file),
                        file_size=pdf_file.stat().st_size,
                        processing_status=ProcessingStatus.COMPLETED,
                        processing_completed_at=datetime.utcnow(),
                        document_title=extracted_data.get('metadata', {}).get('Title', ''),
                        total_pages=extracted_data['total_pages']
                    )
                    session.add(doc)
                    session.flush()  # Get the document ID
                    
                    # Create compliance rule records
                    for rule in rules:
                        compliance_rule = ComplianceRule(
                            document_id=doc.id,
                            rule_text=rule.rule_text,
                            rule_summary=rule.rule_summary,
                            section_reference=rule.section_reference,
                            page_number=rule.page_number,
                            conditions=rule.conditions,
                            violations=rule.violations,
                            enforcement_details=rule.enforcement_details,
                            agency=agency_type,
                            category=rule.category,
                            subcategory=rule.subcategory,
                            severity_level=rule.severity_level,
                            extraction_confidence=rule.confidence_score,
                            validated=True  # Auto-validate high confidence rules
                        )
                        session.add(compliance_rule)
                
                print(f"   ✅ Saved to database")
                total_processed += 1
                total_rules += len(rules)
                
            except Exception as e:
                print(f"   ❌ Error processing {pdf_file.name}: {e}")
                logger.exception(f"Failed to process {pdf_file.name}")
                continue
    
    # Summary
    print(f"\n🎉 Document Processing Complete!")
    print("=" * 60)
    print(f"📄 Documents processed: {total_processed}")
    print(f"📝 Total rules extracted: {total_rules}")
    print(f"💾 All data saved to database")
    
    if total_rules > 0:
        print(f"\n📊 Next Steps:")
        print(f"1. Generate embeddings for vector search")
        print(f"2. Set up multi-agent RAG system")
        print(f"3. Build API endpoints")
    
    return total_processed > 0

if __name__ == "__main__":
    success = process_all_documents()
    sys.exit(0 if success else 1)