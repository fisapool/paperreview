# Bentong Ginger RAG Corpus

A curated retrieval corpus for Bentong ginger research, prioritizing Malaysian sources and focusing on English content with LLaMA 2 13B embeddings and QLoRA fine-tuning.

## Overview

This project builds a high-quality retrieval corpus focused on Bentong ginger research, with emphasis on Malaysian sources (MARDI, Malaysian universities, MyJurnal). The corpus focuses on English content, uses LLaMA 2 13B embeddings with QLoRA fine-tuning, and provides tool-assisted manual curation workflows.

## Features

- **Malaysian Source Priority**: Focuses on MARDI, Malaysian universities (UPM, UKM, USM, UM), and MyJurnal
- **English Content Focus**: Optimized for English sources without translation overhead
- **LLaMA 2 13B Embeddings**: High-quality embeddings with 4-bit quantization
- **QLoRA Fine-tuning**: Efficient fine-tuning on Bentong ginger corpus
- **Quality Scoring**: Automated relevance scoring for corpus curation
- **Tool-Assisted Curation**: Manual review workflows for high-quality results
- **Comprehensive Pipeline**: End-to-end processing from source discovery to vector storage

## Directory Structure

```
paperreview/
├── sources/
│   ├── raw_pdfs/          # Downloaded PDFs
│   ├── text/              # Extracted text files
│   ├── metadata/          # JSON metadata per document
│   ├── ocr_text/          # OCR output for scanned docs
│   └── html_pages/        # Saved web pages
├── corpus/
│   ├── metadata.jsonl     # Master metadata file
│   ├── chunks.jsonl       # Chunked text with metadata
│   └── permissions.md     # Copyright & permissions log
├── scripts/
│   ├── 01_search_apis.py      # Search CrossRef, Semantic Scholar, Unpaywall
│   ├── 02_download_manager.py # Download PDFs with logging
│   ├── 03_extract_text.py     # GROBID + pdfplumber + Tesseract
│   ├── 04_chunk_text.py       # Text chunking with overlap
│   ├── 06_ingest_chromadb.py  # Embed & ingest to ChromaDB
│   ├── 07_fine_tune_llama2.py # LLaMA 2 QLoRA fine-tuning
│   ├── 08_selenium_scraper.py # Selenium web scraping for Malaysian sources
│   ├── 09_selenium_downloader.py # Selenium-based PDF downloader
│   ├── 10_enhanced_research_tools.py # Researchably, Scholarcy, Sorcero integration
│   └── utils/
│       ├── metadata_schema.py
│       └── quality_scorer.py
├── config/
│   ├── keywords.yaml      # English/Malay keywords
│   ├── sources.yaml       # Target repositories/APIs
│   └── settings.yaml      # API keys, chunk size, etc.
├── logs/
│   └── download_log.csv   # URL, date, status tracking
├── chromadb_store/        # ChromaDB persistence directory
├── requirements.txt
└── README.md
```

## Installation

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd paperreview
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Install external tools**:
   - **Tesseract OCR**: Download from [GitHub](https://github.com/tesseract-ocr/tesseract)
   - **GROBID** (optional): Use Docker: `docker run -t --rm -p 8070:8070 lfoppiano/grobid:0.8.0`

4. **Set up API keys**:
   ```bash
   export HUGGINGFACE_TOKEN="your-huggingface-token"  # For LLaMA 2 access
   export WANDB_API_KEY="your-wandb-key"  # Optional for experiment tracking
   
   # Enhanced research tools (optional)
   export RESEARCHABLY_API_KEY="your-researchably-key"
   export SCHOLARCY_API_KEY="your-scholarcy-key"
   export SORCERO_API_KEY="your-sorcero-key"
   ```

## Usage

### Quick Start

Run the complete pipeline:

```bash
# 1. Search APIs for papers
python scripts/01_search_apis.py

# 2. Download PDFs (manual curation step)
python scripts/02_download_manager.py

# 3. Extract text from PDFs
python scripts/03_extract_text.py

# 4. Chunk text for vector storage
python scripts/04_chunk_text.py

# 5. Generate embeddings and ingest to ChromaDB
python scripts/06_ingest_chromadb.py

# 6. Fine-tune LLaMA 2 with QLoRA (optional)
python scripts/07_fine_tune_llama2.py

# 7. Selenium-based scraping (alternative approach)
python scripts/08_selenium_scraper.py

# 8. Selenium-based PDF downloader (for complex sources)
python scripts/09_selenium_downloader.py

# 9. Enhanced research tools (Researchably, Scholarcy, Sorcero)
python scripts/10_enhanced_research_tools.py
```

### Individual Scripts

#### 1. API Search (`01_search_apis.py`)
Searches CrossRef, Semantic Scholar, and Unpaywall APIs for relevant papers.

```bash
python scripts/01_search_apis.py
```

**Output**: `logs/api_search_results.csv` with candidate papers

#### 2. Download Manager (`02_download_manager.py`)
Downloads PDFs from curated candidate list with rate limiting and logging.

```bash
python scripts/02_download_manager.py
```

**Output**: PDFs in `sources/raw_pdfs/`, download log in `logs/download_log.csv`

#### 3. Text Extraction (`03_extract_text.py`)
Extracts text from PDFs using multiple methods (pdfplumber, PyMuPDF, Tesseract OCR).

```bash
python scripts/03_extract_text.py
```

**Output**: Extracted text in `sources/text/`, metadata in `sources/metadata/`

#### 4. Text Chunking (`04_chunk_text.py`)
Creates 500-1000 token chunks with 20% overlap for vector storage.

```bash
python scripts/04_chunk_text.py
```

**Output**: Chunks in `corpus/chunks.jsonl`

#### 5. Malay Translation (`05_translate_malay.py`)
Translates Malay titles/abstracts to English using Google Translate API.

```bash
python scripts/05_translate_malay.py
```

**Output**: Updated metadata and chunks with English translations

#### 6. ChromaDB Ingestion (`06_ingest_chromadb.py`)
Generates embeddings and ingests chunks into ChromaDB.

```bash
python scripts/06_ingest_chromadb.py
```

**Output**: ChromaDB collections with embeddings

#### 7. Selenium Web Scraper (`08_selenium_scraper.py`)
Scrapes Malaysian academic websites (MARDI, MyJurnal, university repositories) using Selenium for dynamic content.

```bash
python scripts/08_selenium_scraper.py
```

**Output**: Scraped documents in `sources/html_pages/scraped_documents.json`

#### 8. Selenium PDF Downloader (`09_selenium_downloader.py`)
Downloads PDFs from sources that require JavaScript or have complex access patterns.

```bash
python scripts/09_selenium_downloader.py
```

**Output**: PDFs in `sources/raw_pdfs/` with Selenium-based extraction

#### 9. Enhanced Research Tools (`10_enhanced_research_tools.py`)
Integrates Researchably, Scholarcy, and Sorcero for advanced paper analysis and quality scoring.

```bash
python scripts/10_enhanced_research_tools.py
```

**Output**: Enhanced corpus with AI-powered analysis in `sources/enhanced_analysis/`

## Configuration

### Keywords (`config/keywords.yaml`)
Define English and Malay keywords for comprehensive search:

```yaml
english_core:
  - "Bentong ginger"
  - "Bentong ginger Zingiber officinale"
  - "Bentong ginger gamma irradiation"
  # ... more keywords

malay_core:
  - "halia Bentong"
  - "Zingiber officinale var. Bentong"
  - "penyinaran gamma halia"
  # ... more keywords
```

### Sources (`config/sources.yaml`)
Configure target repositories and search parameters:

```yaml
malaysian_priority:
  institutions:
    - name: "MARDI"
      url: "https://www.mardi.gov.my"
      search_patterns:
        - "site:mardi.gov.my"
        - "site:mardi.gov.my \"halia\""
```

### Settings (`config/settings.yaml`)
Configure API keys, chunk parameters, and embedding models:

```yaml
api_keys:
  openai: "${OPENAI_API_KEY}"
  google_translate: "${GOOGLE_TRANSLATE_API_KEY}"

text_processing:
  chunk_size_tokens: 800
  chunk_overlap_tokens: 160
  min_chunk_size: 100
  max_chunk_size: 1200
```

## Quality Scoring

The system uses automated quality scoring to prioritize relevant content:

- **+3**: Primary experimental data, Malaysian institution, Bentong-specific
- **+2**: Malaysian review/technical report, gamma irradiation focus
- **+1**: Non-Malaysian peer-reviewed, general ginger mutation
- **0**: Marginally relevant
- **-1**: Irrelevant (excluded from corpus)

## Data Schema

### Document Metadata
```json
{
  "id": "doc0001",
  "title": "Effects of Gamma Irradiation on Bentong Ginger",
  "authors": ["Ahmad, M.", "Siti, N."],
  "year": 2021,
  "journal": "Journal of Agricultural Science",
  "type": "journal",
  "institution": "MARDI",
  "doi": "10.1234/jas.2021.001",
  "url": "https://example.com/paper",
  "language": "en",
  "quality_score": 3,
  "download_date": "2025-10-16T10:18:00"
}
```

### Chunk Metadata
```json
{
  "id": "doc0001_chunk_000",
  "text": "This study investigated the effects of gamma irradiation...",
  "source_id": "doc0001",
  "page": 3,
  "section": "Materials and Methods",
  "language": "en",
  "token_count": 150,
  "title": "Effects of Gamma Irradiation on Bentong Ginger",
  "authors": ["Ahmad, M.", "Siti, N."],
  "year": 2021,
  "institution": "MARDI",
  "quality_score": 3
}
```

## Retrieval Testing

Test retrieval quality with sample queries:

```python
# Test queries
queries = [
    "What are the effects of gamma irradiation on Bentong ginger bioactive compounds?",
    "Describe mutation breeding protocols for Zingiber officinale in Malaysia",
    "MARDI research on halia Bentong agronomic performance"
]

# Query both collections
for query in queries:
    results = collection.query(query_texts=[query], n_results=5)
    print(f"Query: {query}")
    print(f"Results: {len(results['ids'][0])} documents")
```

## Monitoring and Maintenance

### Google Scholar Alerts
Set up alerts for:
- "Bentong ginger"
- "halia Bentong"
- "gamma irradiation Zingiber officinale Malaysia"

### Quarterly Updates
- Review new publications
- Re-run quality scoring
- Update embeddings if models change
- Version control corpus snapshots

## Troubleshooting

### Common Issues

1. **API Rate Limits**: Scripts include rate limiting, but you may need to adjust intervals
2. **PDF Extraction Failures**: Check if PDFs are image-based and need OCR
3. **Translation Errors**: Verify Google Translate API key and quota
4. **ChromaDB Issues**: Ensure sufficient disk space for vector storage

### Logs
Check log files in `logs/` directory:
- `api_search.log`: API search results
- `download_manager.log`: PDF download status
- `text_extraction.log`: Text extraction process
- `text_chunking.log`: Chunking process
- `malay_translation.log`: Translation process
- `chromadb_ingestion.log`: Embedding generation

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is for academic research purposes. Please respect copyright and licensing of source materials.

## Citation

If you use this corpus in your research, please cite:

```bibtex
@software{bentong_ginger_rag_corpus,
  title={Bentong Ginger RAG Corpus: A Curated Retrieval Corpus for Malaysian Agricultural Research},
  author={Your Name},
  year={2025},
  url={https://github.com/your-repo/bentong-ginger-rag-corpus}
}
```

## Support

For questions or issues:
1. Check the troubleshooting section
2. Review log files
3. Open an issue on GitHub
4. Contact the maintainers

---

**Note**: This project prioritizes quality over quantity, focusing on Malaysian sources and maintaining high standards for academic research.
# paperreview
