# Quick Start Guide

This guide will help you get the E-Commerce Compliance RAG system up and running in under an hour.

## Prerequisites

Before you begin, ensure you have:

- **Python 3.12+** installed
- **PostgreSQL 15+** installed and running
- **Ollama** installed with Llama 3.1 8B model
- **OpenAI API key** (for embeddings)
- **Git** for version control

## Installation Steps

### 1. Clone and Setup Environment

```bash
# Clone the repository
git clone https://github.com/yourusername/ecommerce-compliance-rag.git
cd ecommerce-compliance-rag

# Create virtual environment
python -m venv compliance-rag-env

# Activate virtual environment
# Windows:
.\compliance-rag-env\Scripts\Activate.ps1
# Linux/Mac:
source compliance-rag-env/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
# Copy example environment file
cp .env.example .env

# Edit .env with your settings:
# - DATABASE_URL=postgresql://postgres:your_password@localhost:5432/ecommerce_compliance
# - OPENAI_API_KEY=sk-your-key-here
# - OLLAMA_MODEL=llama3.1:8b
```

### 3. Install and Start Ollama

```bash
# Install Ollama from https://ollama.ai

# Pull Llama 3.1 8B model
ollama pull llama3.1:8b

# Start Ollama server (in a separate terminal)
ollama serve
```

## Running the System

The system is organized into phases. Run each phase in order:

### Phase 1: Data Foundation (45-60 minutes)

Processes regulatory documents and extracts compliance rules.

```bash
python run_phase1.py
```

**What it does:**
- Sets up PostgreSQL database
- Processes 13 regulatory documents (FDA, CPSC, FTC)
- Extracts 859 compliance rules using local Ollama
- Creates database backup

**Output:**
- 859 compliance rules in database
- Backup files in `/backups/` directory

### Phase 2: Vector Database (5-10 minutes)

Generates embeddings and sets up vector search.

```bash
python run_phase2.py
```

**What it does:**
- Generates embeddings for all 859 rules (OpenAI)
- Tests agent-specific vector stores
- Benchmarks search performance

**Output:**
- 859 embeddings stored in database
- Optimization report in `/backups/`
- Cost: ~$0.02

### Phase 3: RAG Engine (Coming Soon)

```bash
python run_phase3.py
```

Will implement the multi-agent RAG compliance system.

## Verification

After completing Phase 1 and 2, verify your setup:

```bash
# Check database
python -c "from database.connection import get_database_manager; db = get_database_manager(); print('Database connected!')"

# Check embeddings
python -c "from database.connection import get_database_manager; from database.models import ComplianceRule; db = get_database_manager(); session = db.get_session(); count = session.query(ComplianceRule).filter(ComplianceRule.embedding_json.isnot(None)).count(); print(f'Embeddings: {count}/859'); session.close()"
```

## Troubleshooting

### Ollama Connection Issues
```bash
# Ensure Ollama is running
ollama serve

# Test Ollama
ollama run llama3.1:8b "Hello"
```

### Database Connection Issues
```bash
# Check PostgreSQL is running
# Windows: Check Services
# Linux: sudo systemctl status postgresql
# Mac: brew services list
```

### OpenAI API Issues
```bash
# Verify API key
python -c "import os; from dotenv import load_dotenv; load_dotenv(); print('API Key:', os.getenv('OPENAI_API_KEY')[:20] + '...')"
```

## Project Structure

```
ecommerce-compliance-rag/
├── run_phase1.py              # Phase 1 runner
├── run_phase2.py              # Phase 2 runner
├── run_phase3.py              # Phase 3 runner (coming soon)
├── scripts/                   # Individual phase scripts
│   ├── setup_database.py
│   ├── process_documents.py
│   ├── generate_embeddings.py
│   └── ...
├── agents/                    # Multi-agent system
├── data_processing/           # Document processing
├── database/                  # Database models
├── regulatory_docs/           # Source documents
└── backups/                   # Database backups
```

## Next Steps

After completing Phase 1 and 2:

1. Review the optimization report in `/backups/`
2. Explore the database to see extracted rules
3. Wait for Phase 3 to implement the RAG engine
4. Check the main README.md for detailed documentation

## Support

For issues or questions:
- Check the main README.md
- Review the requirements.md in `.kiro/specs/`
- Check the SESSION_CONTEXT.md for current status

## Cost Estimate

- **Phase 1:** $0 (uses local Ollama)
- **Phase 2:** ~$0.02 (OpenAI embeddings)
- **Total:** ~$0.02 one-time cost

## Time Estimate

- **Phase 1:** 45-60 minutes (one-time)
- **Phase 2:** 5-10 minutes (one-time)
- **Total:** ~1 hour for complete setup
