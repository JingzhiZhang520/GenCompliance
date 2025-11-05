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

### ✅ **COMPLETED (Phase 0 & Partial Phase 1):**
- ✅ Project requirements definition and specification
- ✅ Multi-agent architecture design decision
- ✅ Comprehensive data collection from official regulatory sources (13 documents)
- ✅ Complete Python project structure creation
- ✅ Python virtual environment setup and activation
- ✅ All project dependencies installed (FastAPI, SQLAlchemy, OpenAI, pdfplumber, tiktoken)
- ✅ PostgreSQL database setup and configuration
- ✅ Complete database schema with 8 tables created
- ✅ Document processing pipeline with anti-hallucination measures
- ✅ GPT-4o-mini integration for rule extraction
- ✅ Production-ready processing scripts
- ✅ **Successful rule extraction validation** (9 rules extracted with 0.95 confidence)

### 🔄 **CURRENT STATUS:** Phase 1 - Sub-Phase 1.4 (Multi-Agent Data Partitioning and Full Document Processing)

### ⏳ **NEXT PHASES:**
- **Phase 2:** Vector Database and Embeddings
- **Phase 3:** RAG Engine and Compliance Analysis  
- **Phase 4:** API and Testing Framework
- **Phase 5:** E-Commerce Platform Integration

## 🚀 Quick Start

### Prerequisites
- Python 3.12+ (tested with 3.12.10)
- PostgreSQL 15+
- OpenAI API key (GPT-4o-mini recommended for cost-effectiveness)
- Git for version control

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/ecommerce-compliance-rag.git
   cd ecommerce-compliance-rag
   ```

2. **Set up virtual environment**
   ```bash
   python -m venv compliance-rag-env
   # Windows:
   .\compliance-rag-env\Scripts\Activate.ps1
   # Linux/Mac:
   source compliance-rag-env/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment**
   ```bash
   cp .env.example .env
   # Edit .env with your actual configuration values:
   # - OPENAI_API_KEY=your_openai_api_key_here
   # - DATABASE_URL=postgresql://postgres:your_password@localhost:5432/compliance_db
   ```

5. **Set up database**
   ```bash
   python scripts/setup_database.py
   ```

6. **Process regulatory documents** (when ready)
   ```bash
   # Copy your regulatory PDFs to regulatory_docs/{fda,cpsc,ftc}/
   python scripts/process_documents.py
   ```

7. **Generate embeddings** (after document processing)
   ```bash
   python scripts/generate_embeddings.py
   ```

## 📁 Project Structure

```
ecommerce-compliance-rag/
├── agents/                     # Multi-agent compliance system
│   ├── base_agent.py          # Base agent interface
│   ├── fda_agent.py           # FDA compliance agent
│   ├── cpsc_agent.py          # CPSC safety agent
│   ├── ftc_agent.py           # FTC advertising agent
│   └── orchestrator.py        # Agent coordination
├── data_processing/           # Document processing pipeline
│   ├── pdf_extractor.py       # PDF text extraction (pdfplumber + PyPDF2)
│   ├── rule_parser.py         # GPT-4o-mini rule extraction with anti-hallucination
│   ├── text_processor.py      # Text preprocessing utilities
│   └── embeddings.py          # OpenAI embedding generation
├── database/                  # Database layer
│   ├── models.py              # SQLAlchemy models (8 tables)
│   ├── connection.py          # PostgreSQL connection management
│   ├── operations.py          # CRUD operations
│   └── vector_store.py        # Vector database operations
├── config/                    # Configuration management
│   ├── settings.py            # Application settings
│   └── logging.py             # Logging configuration
├── regulatory_docs/           # Regulatory document storage
│   ├── fda/                   # FDA documents (5 documents)
│   ├── cpsc/                  # CPSC documents (5 documents)
│   └── ftc/                   # FTC documents (3 documents)
├── scripts/                   # Production scripts
│   ├── process_documents.py   # Main document processing pipeline
│   ├── generate_embeddings.py # Embedding generation
│   └── setup_database.py      # Database initialization
├── tests/                     # Test framework
└── compliance-rag-env/        # Virtual environment (not in git)
```

## 🛡️ Anti-Hallucination Strategy

Our rule extraction system implements multiple layers of validation to ensure accuracy:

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
# OpenAI Configuration
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_MODEL=gpt-4o-mini  # Cost-effective choice
OPENAI_EMBEDDING_MODEL=text-embedding-3-large

# Database Configuration
DATABASE_URL=postgresql://postgres:password@localhost:5432/compliance_db

# Agent Configuration
FDA_AGENT_ENABLED=true
CPSC_AGENT_ENABLED=true
FTC_AGENT_ENABLED=true
SAFETY_BIAS_THRESHOLD=85  # Favor false positives for safety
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

**Document Processing Test Results:**
- ✅ Successfully extracted 102,075 characters from 42 pages (FDA Food Labeling Guide)
- ✅ Extracted 9 compliance rules with 0.95 average confidence score
- ✅ All rules properly categorized with CFR section references
- ✅ Anti-hallucination validation working correctly
- ✅ GPT-4o-mini performing excellently for regulatory text analysis

## 📈 Development Phases

### Phase 1: Data Foundation and Multi-Agent Setup 🔄 85% Complete
- ✅ **Sub-Phase 1.1:** Development Environment Setup (100%)
- ✅ **Sub-Phase 1.2:** Document Processing Pipeline (100%)
- ✅ **Sub-Phase 1.3:** Database Schema and Models (100%)
- ⏳ **Sub-Phase 1.4:** Multi-Agent Data Partitioning (Pending)

### Phase 2: Vector Database and Embeddings ⏳ Ready to Start
- Embedding generation for all compliance rules
- Vector database setup (Pinecone or pgvector)
- Similarity search implementation
- Hybrid search optimization

### Phase 3: RAG Engine and Compliance Analysis ⏳ Pending
- Multi-agent RAG implementation
- Compliance analysis logic with safety bias
- Decision engine development
- Agent orchestration system

### Phase 4: API and Testing Framework ⏳ Pending
- REST API development
- Comprehensive testing suite
- Performance optimization
- Error handling and monitoring

### Phase 5: E-Commerce Platform Integration ⏳ Pending
- Full-stack web application
- User management system
- Product catalog with compliance integration
- Live demonstration platform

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