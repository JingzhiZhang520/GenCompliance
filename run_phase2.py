#!/usr/bin/env python3
"""
PHASE 2: Vector Database and Embeddings
Run this script to generate embeddings and set up agent-specific vector stores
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
print("PHASE 2: VECTOR DATABASE AND EMBEDDINGS")
print("="*70)
print("\nThis phase will:")
print("  1. Generate embeddings for all 859 rules (OpenAI)")
print("  2. Test agent-specific vector stores")
print("  3. Benchmark and optimize search performance")
print("\nEstimated time: 5-10 minutes")
print("Estimated cost: ~$0.02 (OpenAI embeddings)")
print("="*70)

response = input("\nReady to start Phase 2? (y/n): ")
if response.lower() != 'y':
    print("Aborted.")
    sys.exit(0)

# Check OpenAI API key
if not os.getenv("OPENAI_API_KEY"):
    print("\nERROR: OPENAI_API_KEY not found in .env file")
    print("Please add your OpenAI API key to continue.")
    sys.exit(1)

# Step 1: Generate embeddings
print("\n[1/3] Generating embeddings...")
from scripts.generate_embeddings import main as generate_embeddings
if generate_embeddings() != 0:
    print("ERROR: Embedding generation failed")
    sys.exit(1)

# Step 2: Test vector stores
print("\n[2/3] Testing agent-specific vector stores...")
from scripts.test_agent_vector_stores import main as test_stores
if test_stores() != 0:
    print("ERROR: Vector store testing failed")
    sys.exit(1)

# Step 3: Optimize and benchmark
print("\n[3/3] Optimizing and benchmarking...")
from scripts.optimize_vector_search import main as optimize
if optimize() != 0:
    print("WARNING: Optimization failed, but continuing...")

print("\n" + "="*70)
print("PHASE 2 COMPLETE!")
print("="*70)
print("\nResults:")
print("  - 859 embeddings generated")
print("  - Agent-specific vector stores operational")
print("  - Search performance benchmarked")
print("  - Ready for Phase 3")
print("\nNext step: Run 'python run_phase3.py' (coming soon)")
print("="*70)
