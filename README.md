# E-Commerce Product Compliance System

A multi-agent RAG (Retrieval-Augmented Generation) system for automated regulatory compliance verification of e-commerce product listings. The system uses specialized AI agents for FDA, CPSC, and FTC regulations to ensure consumer safety and regulatory compliance.

## 🎯 Project Overview

This system addresses the critical need for automated regulatory compliance in e-commerce by implementing a complete full-stack solution that includes both an AI-powered compliance engine and a functional e-commerce platform for real-world testing and demonstration.

### Core Problem
E-commerce platforms need to verify that product listings comply with FDA, CPSC, and FTC regulations before allowing them to be sold. Manual review doesn't scale, and current rule-based systems lack contextual understanding.

### Solution Architecture
**Product Listing Input** → **Multi-Agent RAG System** (retrieves relevant regulations from vector DB) → **LLM Reasoning** (analyzes compliance) → **Decision Output**: APPROVE / FLAG FOR REVIEW / REJECT

### Design Philosophy - CRITICAL
- **Consumer safety takes absolute priority** over seller experience
- Better to have **FALSE POSITIVES** (flag compliant products for review) than **FALSE NEGATIVES** (allow non-compliant products through)
- The system is **biased toward over-flagging** for safety

## 🏗️ Multi-Agent Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   FDA Agent     │    │   CPSC Agent    │    │   FTC Agent     │
│ Food & Health   │    │ Product Safety  │    │ Advertising     │
│ Claims          │    │ Standards       │    │ Claims          │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 │
                    ┌─────────────────┐
                    │  Orchestrator   │
                    │ Decision Engine │
                    │ Safety Bias     │
                    └─────────────────┘
                                 │
                    ┌─────────────────┐
                    │  E-Commerce     │
                    │   Platform      │
                    │ (Phase 5)       │
                    └─────────────────┘
```

## 📊 Current Project Status

### 🎉 **PHASE 2 COMPLETE - 100%!**

**✅ Phase 1 Complete - Data Foundation:**
- **859 compliance rules** successfully extracted from 13 regulatory documents
- **100% processing success rate** across all agencies
- **94.9% average confidence** in extracted rules
- **Multi-agent architecture** fully operational with specialized domain expertise
- **$0 cost** - Uses local Ollama (Llama 3.1 8B)

**✅ Phase 2 Complete - Vector Database & Embeddings:**
- **859 embeddings generated** using OpenAI text-embedding-3-small (1536 dimensions)
- **JSON-based vector storage** in PostgreSQL (no pgvector extension needed)
- **Agent-specific vector stores** for FDA, CPSC, and FTC
- **Hybrid search** combining vector similarity + keyword matching
- **100% coverage** - All 859 rules accessible through agent interfaces
- **Performance benchmarked** - 1.4-2.1s query time (limited by OpenAI API latency)
- **~$0.02 cost** - One-time embedding generation

**🏛️ Agent-Specific Results:**
- **FDA Agent:** 425 rules with embeddings (food labeling, health claims, allergens)
- **CPSC Agent:** 111 rules with embeddings (toy safety, children's products)
- **FTC Agent:** 323 rules with embeddings (advertising, endorsements)

**📈 System Metrics:**
- **Total Rules:** 859
- **Embedding Coverage:** 100%
- **Query Performance:** 1.4-2.1s average
- **Similarity Threshold:** 0.5 (optimized)
- **Total Cost:** ~$0.02 (one-time)

**✅ Phase 3 Complete - Multi-Agent RAG Engine:**
- **FDA, CPSC, FTC agents** built with specialized prompts
- **LLM integration** using OpenAI GPT-4o-mini
- **Decision engine** with safety-biased aggregation
- **Tested successfully** with diverse product scenarios
- **Average confidence:** 78.9%
- **Safety bias active:** Conservative decision-making

### 🚀 **CURRENT: Phase 3.4** Backend Enhancements

**In Progress:**
- **Parallel agent execution** (3x speed improvement: 30s → 10s)
  - Convert agents to async/await pattern
  - Implement asyncio.gather() for concurrent execution
  - Optimize database queries for parallel access
- **Database persistence** (save assessments, avoid re-processing)
  - Save ComplianceAssessment results to database
  - Implement assessment caching (check DB before running agents)
  - Store agent decisions and confidence scores
- **LLM-driven product status** (APPROVED/PENDING_REVIEW/REJECTED)
  - Orchestrator determines final product status based on agent assessments
  - Store status in database with assessment results
  - Return structured decision with violations and citations

### 🎯 **NEXT: Phase 4** API Development

**After Phase 3.4:**
- Build FastAPI REST endpoints
- Implement batch processing
- Add comprehensive testing
- Create API documentation

## 🚀 Quick Start

### Prerequisites
- Python 3.12+ (tested with 3.12.10)
- PostgreSQL 15+
- **Ollama with Llama 3.1 8B model** (for local rule extraction)
- **OpenAI API key** (for embeddings and LLM analysis)
- Git for version control

### Installation

1. **Clone and setup**
   ```bash
   git clone https://github.com/yourusername/ecommerce-compliance-rag.git
   cd ecommerce-compliance-rag
   python -m venv compliance-rag-env
   
   # Windows:
   .\compliance-rag-env\Scripts\Activate.ps1
   # Linux/Mac:
   source compliance-rag-env/bin/activate
   
   pip install -r requirements.txt
   ```

2. **Install Ollama**
   ```bash
   # Install from https://ollama.ai
   ollama pull llama3.1:8b
   ollama serve  # Keep running in separate terminal
   ```

3. **Configure environment**
   ```bash
   cp .env.example .env
   # Edit .env with:
   # - DATABASE_URL=postgresql://postgres:password@localhost:5432/ecommerce_compliance
   # - OPENAI_API_KEY=sk-your-key-here
   # - OLLAMA_MODEL=llama3.1:8b
   ```

### Running the System

**Option 1: Automated Phase Runners (Recommended)**

Run each phase with a single command:

```bash
# Phase 1: Extract 859 compliance rules (45-60 min, $0)
python run_phase1.py

# Phase 2: Generate embeddings & vector stores (5-10 min, ~$0.02)
python run_phase2.py

# Phase 3: Test compliance agents (2-3 min, ~$0.10-0.20)
python run_phase3.py
```

**Option 2: Manual Step-by-Step**

Run individual scripts for more control:

```bash
# Phase 1: Data Foundation
python scripts/setup_database.py
python scripts/process_documents.py
python scripts/backup_database.py

# Phase 2: Vector Database
python scripts/generate_embeddings.py
python scripts/test_agent_vector_stores.py
python scripts/optimize_vector_search.py

# Phase 3: RAG Engine
python scripts/test_compliance_agents.py

# Comprehensive Test (all phases)
python scripts/test_end_to_end.py
```

See [QUICKSTART.md](QUICKSTART.md) for detailed instructions.

## 📁 Project Structure

```
ecommerce-compliance-rag/
├── run_phase1.py              # ✅ Phase 1 runner (data foundation)
├── run_phase2.py              # ✅ Phase 2 runner (vector database)
├── run_phase3.py              # ✅ Phase 3 runner (RAG engine)
├── QUICKSTART.md              # ✅ Quick start guide
├── agents/                    # Multi-agent compliance system
│   ├── vector_stores.py       # ✅ Agent-specific vector stores
│   ├── base_agent.py          # ✅ Base agent interface
│   ├── fda_agent.py           # ✅ FDA compliance agent
│   ├── cpsc_agent.py          # ✅ CPSC safety agent
│   ├── ftc_agent.py           # ✅ FTC advertising agent
│   └── orchestrator.py        # ✅ Multi-agent coordinator (master agent)
├── data_processing/           # Document processing pipeline
│   ├── pdf_extractor.py       # ✅ PDF text extraction
│   ├── ollama_rule_parser.py  # ✅ Local Llama 3.1 8B rule extraction
│   ├── similarity_search.py   # ✅ Vector similarity search
│   ├── text_processor.py      # Text preprocessing utilities
│   └── embeddings.py          # Embedding generation utilities
├── database/                  # Database layer
│   ├── models.py              # ✅ SQLAlchemy models (8 tables)
│   ├── connection.py          # ✅ PostgreSQL connection management
│   ├── operations.py          # CRUD operations
│   └── vector_store.py        # Vector database operations
├── scripts/                   # Individual phase scripts
│   ├── setup_database.py      # ✅ Database initialization
│   ├── process_documents.py   # ✅ Document processing
│   ├── backup_database.py     # ✅ Database backup
│   ├── generate_embeddings.py # ✅ Embedding generation
│   ├── test_agent_vector_stores.py # ✅ Vector store testing
│   ├── optimize_vector_search.py # ✅ Performance optimization
│   ├── test_compliance_agents.py # ✅ Agent testing
│   └── test_end_to_end.py     # ✅ Comprehensive system test
├── regulatory_docs/           # Source documents (13 PDFs)
│   ├── fda/                   # ✅ 5 FDA documents
│   ├── cpsc/                  # ✅ 5 CPSC documents
│   └── ftc/                   # ✅ 3 FTC documents
├── backups/                   # Database backups (gitignored)
└── compliance-rag-env/        # Virtual environment (gitignored)
```

## � Loctal Ollama Integration

**Why We Migrated from OpenAI to Local Ollama:**

### 🎯 **Key Benefits:**
- **🔒 Reliability:** No API rate limits or service outages
- **💰 Cost-Free:** Zero ongoing API costs after initial setup
- **🏠 Privacy:** All processing happens locally
- **⚡ Performance:** Consistent processing speed with local GPU acceleration
- **🔧 Control:** Full control over model behavior and parameters

### 📊 **Performance Comparison:**
| Metric | OpenAI GPT-4o-mini | Local Llama 3.1 8B |
|--------|-------------------|-------------------|
| **Reliability** | ❌ API outages | ✅ 100% uptime |
| **Cost** | 💰 $0.15/1M tokens | ✅ $0 (free) |
| **Speed** | ⏱️ Variable (API limits) | ✅ Consistent |
| **Privacy** | ❌ Data sent to OpenAI | ✅ Fully local |
| **Quality** | 95% confidence | ✅ 94.9% confidence |

### 🛠️ **Implementation Details:**
- **Model:** Llama 3.1 8B (optimized for regulatory text)
- **Hardware:** RTX 4060 GPU acceleration
- **Processing:** 3-5 minutes per document
- **Memory:** ~8GB VRAM usage
- **Output:** Structured JSON with confidence scoring

## 🛡️ Anti-Hallucination Strategy

Our local Ollama rule extraction system implements multiple layers of validation to ensure accuracy:

### 1. **Conservative Extraction Approach**
- Temperature set to 0.1 for deterministic results
- Only extract explicitly stated rules
- Require exact text quotes from source documents
- Flag uncertain content for manual review

### 2. **Multi-Layer Validation**
- Source quote verification against original text
- Confidence scoring (minimum 70% threshold)
- Structured JSON schema enforcement
- Cross-validation against complete document

### 3. **Quality Controls**
- Minimum rule length requirements
- Required field validation
- Extraction method logging
- Audit trail for all extractions

## 🔧 Configuration

### Critical Environment Variables

```bash
# Local Ollama Configuration (Primary)
OLLAMA_MODEL=llama3.1:8b  # Local Llama 3.1 8B model
OLLAMA_HOST=http://localhost:11434  # Default Ollama server

# Database Configuration
DATABASE_URL=postgresql://postgres:password@localhost:5432/compliance_db

# Agent Configuration
FDA_AGENT_ENABLED=true
CPSC_AGENT_ENABLED=true
FTC_AGENT_ENABLED=true
SAFETY_BIAS_THRESHOLD=85  # Favor false positives for safety

# Legacy OpenAI Configuration (Deprecated)
# OPENAI_API_KEY=your_openai_api_key_here  # No longer needed
# OPENAI_MODEL=gpt-4o-mini  # Replaced by local Ollama
```

## 📊 Data Sources

The system processes official regulatory documents from:

### FDA Sources (5 documents):
- FDA Food Labeling Guide
- FDA Health Claims Guidance
- FDA Nutrient Content Claims Guide
- FDA Structure/Function Claims Guide
- FDA Food Allergen Q&A

### CPSC Sources (5 documents):
- CPSC Toy Safety Guidance
- CPSC Children's Products Guidance
- CPSC Third Party Testing Requirements
- CPSC Small Parts/Choking Hazards
- CPSC Lead Content Limits

### FTC Sources (3 documents):
- FTC Endorsement Guides (CFR 255)
- FTC Dietary Supplements Advertising Guide
- FTC Internet Marketing Guidelines

## 🧪 Validation Results

**Multi-Agent Document Processing Results:**
- ✅ **13/13 documents processed** successfully (100% success rate)
- ✅ **859 compliance rules extracted** with 94.9% average confidence
- ✅ **Zero low-confidence rules** (all above 0.8 confidence threshold)
- ✅ **Authentic regulatory content** verified with real CFR section references
- ✅ **Local Ollama processing** eliminates API reliability issues
- ✅ **Comprehensive backup system** protects against data loss

**Quality Metrics (Local Ollama Llama 3.1 8B):**
- **FDA Rules:** 425 rules, 0.949 avg confidence, 100% authentic CFR references
- **CPSC Rules:** 111 rules, 0.949 avg confidence, real ASTM F963 standards  
- **FTC Rules:** 323 rules, 0.950 avg confidence, authentic advertising regulations
- **Processing Time:** 45-60 minutes total (local processing, no API limits)
- **Data Integrity:** Only 6 potential duplicates out of 859 rules (99.3% unique)
- **Cost:** $0 (completely local processing, no API costs)

## 📈 Development Phases

### Phase 1: Data Foundation and Multi-Agent Setup ✅ 100% Complete
- ✅ **Sub-Phase 1.1:** Development Environment Setup (100%)
- ✅ **Sub-Phase 1.2:** Document Processing Pipeline (100%)
- ✅ **Sub-Phase 1.3:** Database Schema and Models (100%)
- ✅ **Sub-Phase 1.4:** Multi-Agent Data Partitioning (100%)
- ✅ **Sub-Phase 1.5:** Database Backup System (100%)

### Phase 2: Vector Database and Embeddings ✅ 100% Complete
- ✅ **Sub-Phase 2.1:** Embedding Infrastructure (100%)
  - Generated 859 embeddings using OpenAI text-embedding-3-small
  - JSON-based vector storage in PostgreSQL
  - Cosine similarity search implementation
  - Query performance benchmarked
- ✅ **Sub-Phase 2.2:** Agent-Specific Vector Stores (100%)
  - FDAVectorStore with food/supplement specialization
  - CPSCVectorStore with toy/children's product specialization
  - FTCVectorStore with advertising/endorsement specialization
  - Hybrid search (vector + keyword) for all agents
  - MultiAgentVectorStore coordinator
- ✅ **Sub-Phase 2.3:** Search Optimization (100%)
  - Similarity thresholds optimized (0.5 for all agents)
  - Hybrid search weights tested (pure vector performs best)
  - Performance benchmarked across 5 product scenarios
  - Comprehensive optimization report generated

### Phase 3: RAG Engine and Compliance Analysis ✅ 100% Complete
- ✅ **Sub-Phase 3.1:** Individual Agent Development (100%)
  - FDA agent with food/health claims expertise
  - CPSC agent with product safety expertise
  - FTC agent with advertising compliance expertise
  - Agent-specific prompt engineering
  - Confidence scoring for each agent
- ✅ **Sub-Phase 3.2:** Agent Coordination (100%)
  - ComplianceOrchestrator for multi-agent coordination
  - Decision aggregation with safety bias
  - Regulatory citation tracking
- ✅ **Sub-Phase 3.3:** RAG Integration (100%)
  - Connected agents to vector stores
  - Implemented retrieval pipeline
  - LLM integration (OpenAI GPT-4o-mini)
  - Final decision engine (APPROVE/FLAG/REJECT)
  - Tested with diverse product scenarios

### Phase 3.4: Backend Enhancements 🔄 In Progress
- ⏳ **Sub-Phase 3.4.1:** Parallel Agent Execution (0%)
  - Convert agents to async/await pattern
  - Implement asyncio.gather() for concurrent execution
  - Optimize for 3x speed improvement (30s → 10s)
  - Test parallel execution with multiple products
- ⏳ **Sub-Phase 3.4.2:** Database Persistence (0%)
  - Save ComplianceAssessment results to database
  - Implement assessment caching (check DB before running agents)
  - Store agent decisions, confidence scores, and violations
  - Avoid re-processing existing assessments
- ⏳ **Sub-Phase 3.4.3:** LLM-Driven Product Status (0%)
  - Orchestrator determines APPROVED/PENDING_REVIEW/REJECTED status
  - Store final status with assessment in database
  - Return structured decision with violations and regulatory citations

### Phase 4: API and Testing Framework ⏳ Pending
- REST API development
- Comprehensive testing suite
- Performance optimization
- Error handling and monitoring

### Phase 5: E-Commerce Platform Integration ⏳ Pending
- **Sub-Phase 5.1:** Frontend Development
  - React application with TypeScript
  - User authentication and authorization
  - Seller dashboard with compliance feedback
  - Buyer interface with approved product catalog
  - Admin panel for compliance review queue
- **Sub-Phase 5.2:** Backend Integration & Workflow Management
  - E-commerce API endpoints
  - User management system
  - Product catalog with compliance integration
  - Product state management (transitions, locking, resubmission)
  - Track product edit history (what changed, when)
  - Seller edit restrictions for PENDING_REVIEW products
  - Admin review backend (review queue, approve/reject actions)
  - Store admin feedback and review notes
  - Order processing functionality
- **Sub-Phase 5.3:** End-to-End Testing and Deployment
  - Test complete seller workflow (product creation → compliance check)
  - Test buyer workflow (browse → purchase approved products)
  - Test admin workflow (review flagged products)
  - Deploy system for live demonstration
  - Validate multi-agent compliance system effectiveness

## 🔒 Security & Privacy

- **API keys and secrets** are never committed to git
- **Regulatory documents** are excluded from version control
- **Database credentials** are environment-specific
- **Virtual environment** is not tracked
- **Comprehensive .gitignore** prevents sensitive data exposure

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/amazing-feature`
3. Commit changes: `git commit -m 'Add amazing feature'`
4. Push to branch: `git push origin feature/amazing-feature`
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## ⚠️ Disclaimer

This system is designed for educational and research purposes. While it uses official regulatory documents, it should not be considered a substitute for professional legal compliance advice. Always consult with qualified regulatory experts for production use.

## 🔗 Links

- [Project Specifications](.kiro/specs/ecommerce-compliance-rag/)
- [Requirements Document](.kiro/specs/ecommerce-compliance-rag/requirements.md)
- [Design Document](.kiro/specs/ecommerce-compliance-rag/design.md)
- [Data Collection Guide](.kiro/specs/ecommerce-compliance-rag/data-collection-guide.md)