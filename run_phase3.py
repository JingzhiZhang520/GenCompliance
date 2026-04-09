#!/usr/bin/env python3
"""
PHASE 3: Multi-Agent RAG Engine
Run this script to test the compliance agents with sample products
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
print("PHASE 3: MULTI-AGENT RAG ENGINE")
print("="*70)
print("\nThis phase will:")
print("  1. Test FDA compliance agent")
print("  2. Test CPSC safety agent")
print("  3. Test FTC advertising agent")
print("  4. Test multi-agent orchestration")
print("  5. Demonstrate safety-biased decision making")
print("\nEstimated time: 2-3 minutes per product")
print("Estimated cost: ~$0.10-0.20 (OpenAI API calls)")
print("="*70)

response = input("\nReady to start Phase 3? (y/n): ")
if response.lower() != 'y':
    print("Aborted.")
    sys.exit(0)

# Check OpenAI API key
if not os.getenv("OPENAI_API_KEY"):
    print("\nERROR: OPENAI_API_KEY not found in .env file")
    print("Please add your OpenAI API key to continue.")
    sys.exit(1)

# Run compliance agent tests
print("\n[1/1] Testing compliance agents...")
from scripts.test_compliance_agents import main as test_agents
if test_agents() != 0:
    print("ERROR: Agent testing failed")
    sys.exit(1)

print("\n" + "="*70)
print("PHASE 3 COMPLETE!")
print("="*70)
print("\nResults:")
print("  - Multi-agent RAG system operational")
print("  - FDA, CPSC, and FTC agents working")
print("  - Safety bias correctly applied")
print("  - Ready for API development")
print("\nNext step: Run 'python run_phase4.py' (coming soon)")
print("="*70)
