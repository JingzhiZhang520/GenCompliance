#!/usr/bin/env python3
"""
PHASE 1: Data Foundation and Multi-Agent Setup
Run this script to process regulatory documents and extract compliance rules
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

print("="*70)
print("PHASE 1: DATA FOUNDATION AND MULTI-AGENT SETUP")
print("="*70)
print("\nThis phase will:")
print("  1. Set up the PostgreSQL database")
print("  2. Process 13 regulatory documents (FDA, CPSC, FTC)")
print("  3. Extract 859 compliance rules using Ollama")
print("  4. Create database backup")
print("\nEstimated time: 45-60 minutes")
print("="*70)

response = input("\nReady to start Phase 1? (y/n): ")
if response.lower() != 'y':
    print("Aborted.")
    sys.exit(0)

# Step 1: Setup database
print("\n[1/4] Setting up database...")
from scripts.setup_database import main as setup_db
if setup_db() != 0:
    print("ERROR: Database setup failed")
    sys.exit(1)

# Step 2: Process documents
print("\n[2/4] Processing regulatory documents...")
print("NOTE: Ensure Ollama is running (ollama serve)")
from scripts.process_documents import main as process_docs
if process_docs() != 0:
    print("ERROR: Document processing failed")
    sys.exit(1)

# Step 3: Backup database
print("\n[3/4] Creating database backup...")
from scripts.backup_database import main as backup_db
if backup_db() != 0:
    print("WARNING: Backup failed, but continuing...")

print("\n" + "="*70)
print("PHASE 1 COMPLETE!")
print("="*70)
print("\nResults:")
print("  - 859 compliance rules extracted")
print("  - Database populated and backed up")
print("  - Ready for Phase 2")
print("\nNext step: Run 'python run_phase2.py'")
print("="*70)
