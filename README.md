# 📚 NLP Data Engineering Pipeline

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/release/python-3100/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code Style: Black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

## From Crawl to Trainable Corpora

End-to-end pipeline for collecting, normalizing, cleaning, deduplicating, segmenting, tokenizing, and training NLP models on heterogeneous PT+EN textual sources.

> [!NOTE]
> This project focuses on **data engineering for NLP**, setting the ceiling for model performance through high-quality data.

---

## 🎯 Goals

- **Ingest** heterogeneous textual data (web, PDFs, structured APIs)
- **Canonicalize** everything to a standard document schema
- **Clean & Dedup** to remove noise and redundancy
- **Build** trainable datasets for Transformer-based models
- **Train & Eval** to validate data quality impact
- **Observability** for full pipeline reproducibility

---

## 🏗️ Architecture

```mermaid
graph LR
    A[Sources] --> B(Ingest / Raw)
    B --> C{Parser}
    C -->|PDF/Docs| D[Text Extraction]
    C -->|Web/HTML| E[HTML Cleaning]
    D & E --> F[Canonical Format]
    F --> G[Dedup & Filter]
    G --> H[Chunking]
    H --> I[Tokenization]
    I --> J[Dataset Build]
    J --> K[Train / Eval]
    
    subgraph Quality Gates
    G
    H
    end
```

---

## 🛠️ Tech Stack

- **Language**: Python 3.10+
- **Data Processing**: `pandas`, `polars`, `pyarrow`
- **NLP**: `transformers` (Hugging Face), `tokenizers`
- **Configuration**: `hydra`, `omegaconf`
- **Quality**: `pre-commit`, `black`, `flake8`

---

## 🚀 Getting Started

### Prerequisites

- Python 3.10+
- [Poetry](https://python-poetry.org/) (Recommended) or pip

### Installation

1. Clone the repository:

   ```bash
   git clone https://github.com/yourusername/nlp-data-pipeline.git
   cd nlp-data-pipeline
   ```

2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   # OR
   poetry install
   ```

3. Install pre-commit hooks:

   ```bash
   pre-commit install
   ```

---

## 📂 Repository Structure

```text
nlp-data-pipeline/
├── .pre-commit-config.yaml  # Code quality checks
├── configs/                 # Hydra configurations
│   └── source.yaml          # ⚙️ CENTRAL SOURCE CONFIG
├── docs/                    # Detailed documentation
│   ├── ADR/                 # Architecture Decision Records
│   ├── CORE.md              # Core Framework Docs 
│   ├── INGESTION.md         # Ingestion Orchestration & Loaders
│   └── CRAWLER.md           # Crawler Architecture & Strategies
├── src/
│   ├── core/                # Foundation (Contracts, Logs, Config)
│   ├── ingestion/           # Runners & Dump Loaders (Wiki, Redis, CC)
│   ├── crawler/             # Base, Web, & File Crawlers
│   ├── parsers/             # Text extraction
│   ├── cleaning/            # Normalization & PII removal
│   ├── dedup/               # MinHash/LSH deduplication
│   ├── tokenization/        # Custom tokenizer training
│   └── train/               # Model training loops
├── data/                    # Local data storage (gitignored)
└── README.md
```

> [!TIP]
> See [docs/CORE.md](docs/CORE.md) for details on the Foundation Framework.

---

## 📄 Canonical Schema

Every document flows through the pipeline in this format:

```json
{
  "doc_id": "sha1(source + uri + timestamp)",
  "source": "web|pdf|wiki",
  "uri": "http://example.com/doc",
  "timestamp": "2026-02-18T10:00:00Z",
  "language": "pt",
  "text": "Full extracted text content...",
  "meta": {
    "title": "Document Title",
    "domain": "example.com",
    "mime": "text/html"
  }
}
```

---

## 🧪 Experiments & Roadmap

We are building this pipeline to strictly evaluate how data quality impacts model performance across different architectures.

### Upcoming Experiments

1. **Baseline Embeddings**: Train **Word2Vec** and **GloVe** on raw vs. clean data to measure semantic coherence shifts.
2. **Statistical Models**: Compare **N-Gram** perplexity on different cleaning levels.
3. **Transformers**: Pre-train **BERT** (bert-base-uncased) and **RoBERTa** models from scratch on our curated corpus.
4. **Eval**: Downstream tasks (GLUE benchmark mechanisms) to prove data engineering ROI.

### Phase Roadmap

- [x] **Phase 1: Ingestion** - Crawlers, Dumps (Wiki/Reddit/CC), and Configuration.
- [ ] **Phase 2: Cleaning** - Normalization, PII Redaction, Language ID.
- [ ] **Phase 3: Deduplication** - MinHash/LSH at scale.
- [ ] **Phase 4: Tokenization** - Custom BPE training.
- [ ] **Phase 5: Training** - Distributed training loops.

---

## 🤝 Contributing

Contributions are welcome! Please check the `docs/` folder for guidelines.

1. Fork the project
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request
