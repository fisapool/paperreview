"""
ChromaDB Ingestion Script for Bentong Ginger RAG Corpus
Generates embeddings (OpenAI + sentence-transformers) and ingests to ChromaDB
"""

import json
import os
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional
import yaml

# ChromaDB and embedding libraries
import chromadb
from chromadb.config import Settings

# LLaMA 2 embeddings
try:
    import torch
    from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig
    from peft import PeftModel
    LLAMA2_AVAILABLE = True
except ImportError:
    LLAMA2_AVAILABLE = False
    logger.warning("LLaMA 2 dependencies not available")

# Sentence transformers
try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False
    logger.warning("sentence-transformers not available")

# Progress tracking
try:
    from tqdm import tqdm
    TQDM_AVAILABLE = True
except ImportError:
    TQDM_AVAILABLE = False

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/chromadb_ingestion.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class ChromaDBIngester:
    """Ingest chunks into ChromaDB with dual embeddings"""
    
    def __init__(self, config_path: str = "config"):
        """Initialize ChromaDB ingester"""
        self.config_path = Path(config_path)
        self.load_config()
        
        # Initialize ChromaDB
        self.chroma_client = chromadb.PersistentClient(
            path=self.settings['chromadb']['persist_directory']
        )
        
        # Initialize embedding models
        self.llama2_model = None
        self.llama2_tokenizer = None
        self.sentence_model = None
        
        if LLAMA2_AVAILABLE:
            self.initialize_llama2()
        
        if SENTENCE_TRANSFORMERS_AVAILABLE:
            self.initialize_sentence_transformers()
        
        # Create collections
        self.create_collections()
    
    def load_config(self):
        """Load configuration"""
        try:
            with open(self.config_path / "settings.yaml", 'r', encoding='utf-8') as f:
                self.settings = yaml.safe_load(f)
        except Exception as e:
            logger.error(f"Error loading configuration: {e}")
            raise
    
    def initialize_llama2(self):
        """Initialize LLaMA 2 model for embeddings"""
        try:
            model_name = self.settings['embeddings']['llama2']['model']
            
            # Load tokenizer
            self.llama2_tokenizer = AutoTokenizer.from_pretrained(
                model_name,
                trust_remote_code=True,
                use_auth_token=os.getenv('HUGGINGFACE_TOKEN')
            )
            
            # Set up quantization
            quantization_config = BitsAndBytesConfig(
                load_in_4bit=True,
                bnb_4bit_quant_type="nf4",
                bnb_4bit_compute_dtype=torch.float16,
                bnb_4bit_use_double_quant=True,
            )
            
            # Load model
            self.llama2_model = AutoModelForCausalLM.from_pretrained(
                model_name,
                quantization_config=quantization_config,
                device_map="auto",
                trust_remote_code=True,
                use_auth_token=os.getenv('HUGGINGFACE_TOKEN')
            )
            
            logger.info(f"LLaMA 2 model loaded: {model_name}")
            
        except Exception as e:
            logger.error(f"Error initializing LLaMA 2 model: {e}")
            self.llama2_model = None
            self.llama2_tokenizer = None
    
    def initialize_sentence_transformers(self):
        """Initialize sentence transformers model"""
        try:
            model_name = self.settings['embeddings']['sentence_transformers']['model']
            self.sentence_model = SentenceTransformer(model_name)
            logger.info(f"Sentence transformers model loaded: {model_name}")
        except Exception as e:
            logger.error(f"Error loading sentence transformers model: {e}")
            self.sentence_model = None
    
    def create_collections(self):
        """Create ChromaDB collections"""
        try:
            # LLaMA 2 collection
            if self.llama2_model:
                self.llama2_collection = self.chroma_client.get_or_create_collection(
                    name=self.settings['chromadb']['collections']['llama2'],
                    metadata={
                        "model": self.settings['embeddings']['llama2']['model'],
                        "dimensions": self.settings['embeddings']['llama2']['dimensions'],
                        "description": "Bentong Ginger RAG Corpus - LLaMA 2 Embeddings"
                    }
                )
                logger.info("LLaMA 2 collection created/retrieved")
            else:
                self.llama2_collection = None
            
            # Sentence transformers collection
            if self.sentence_model:
                self.sentence_collection = self.chroma_client.get_or_create_collection(
                    name=self.settings['chromadb']['collections']['sentence_transformers'],
                    metadata={
                        "model": self.settings['embeddings']['sentence_transformers']['model'],
                        "dimensions": self.settings['embeddings']['sentence_transformers']['dimensions'],
                        "description": "Bentong Ginger RAG Corpus - Sentence Transformers Embeddings"
                    }
                )
                logger.info("Sentence transformers collection created/retrieved")
            else:
                self.sentence_collection = None
        
        except Exception as e:
            logger.error(f"Error creating collections: {e}")
            raise
    
    def generate_llama2_embeddings(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings using LLaMA 2 model
        
        Args:
            texts: List of texts to embed
            
        Returns:
            List of embedding vectors
        """
        if not self.llama2_model or not self.llama2_tokenizer:
            raise ValueError("LLaMA 2 model not initialized")
        
        try:
            embeddings = []
            
            for text in texts:
                # Tokenize text
                inputs = self.llama2_tokenizer(
                    text,
                    return_tensors="pt",
                    truncation=True,
                    max_length=512,
                    padding=True
                )
                
                # Get hidden states from the model
                with torch.no_grad():
                    outputs = self.llama2_model(**inputs, output_hidden_states=True)
                    # Use the last hidden state and take mean pooling
                    hidden_states = outputs.hidden_states[-1]  # Last layer
                    attention_mask = inputs['attention_mask']
                    
                    # Mean pooling
                    masked_embeddings = hidden_states * attention_mask.unsqueeze(-1)
                    pooled_embeddings = masked_embeddings.sum(dim=1) / attention_mask.sum(dim=1, keepdim=True)
                    
                    embeddings.append(pooled_embeddings.squeeze().cpu().numpy().tolist())
            
            return embeddings
            
        except Exception as e:
            logger.error(f"Error generating LLaMA 2 embeddings: {e}")
            raise
    
    def generate_sentence_embeddings(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings using sentence transformers
        
        Args:
            texts: List of texts to embed
            
        Returns:
            List of embedding vectors
        """
        if not self.sentence_model:
            raise ValueError("Sentence transformers model not initialized")
        
        try:
            embeddings = self.sentence_model.encode(texts)
            return embeddings.tolist()
            
        except Exception as e:
            logger.error(f"Error generating sentence transformers embeddings: {e}")
            raise
    
    def process_chunks_batch(self, chunks: List[Dict[str, Any]], batch_size: int = 100):
        """
        Process chunks in batches for embedding generation
        
        Args:
            chunks: List of chunk dictionaries
            batch_size: Number of chunks to process at once
        """
        total_chunks = len(chunks)
        logger.info(f"Processing {total_chunks} chunks in batches of {batch_size}")
        
        # Prepare progress bar
        if TQDM_AVAILABLE:
            pbar = tqdm(total=total_chunks, desc="Processing chunks")
        else:
            pbar = None
        
        try:
            for i in range(0, total_chunks, batch_size):
                batch = chunks[i:i + batch_size]
                batch_texts = [chunk['text'] for chunk in batch]
                batch_ids = [chunk['id'] for chunk in batch]
                batch_metadata = [self.prepare_chunk_metadata(chunk) for chunk in batch]
                
                # Generate LLaMA 2 embeddings
                if self.llama2_collection and self.llama2_model:
                    try:
                        llama2_embeddings = self.generate_llama2_embeddings(batch_texts)
                        self.llama2_collection.add(
                            ids=batch_ids,
                            embeddings=llama2_embeddings,
                            metadatas=batch_metadata,
                            documents=batch_texts
                        )
                        logger.info(f"Added {len(batch)} chunks to LLaMA 2 collection")
                    except Exception as e:
                        logger.error(f"Error adding to LLaMA 2 collection: {e}")
                
                # Generate sentence transformers embeddings
                if self.sentence_collection and self.sentence_model:
                    try:
                        sentence_embeddings = self.generate_sentence_embeddings(batch_texts)
                        self.sentence_collection.add(
                            ids=batch_ids,
                            embeddings=sentence_embeddings,
                            metadatas=batch_metadata,
                            documents=batch_texts
                        )
                        logger.info(f"Added {len(batch)} chunks to sentence transformers collection")
                    except Exception as e:
                        logger.error(f"Error adding to sentence transformers collection: {e}")
                
                # Update progress
                if pbar:
                    pbar.update(len(batch))
                
                # Small delay to avoid rate limiting
                import time
                time.sleep(0.1)
        
        finally:
            if pbar:
                pbar.close()
    
    def prepare_chunk_metadata(self, chunk: Dict[str, Any]) -> Dict[str, Any]:
        """
        Prepare chunk metadata for ChromaDB
        
        Args:
            chunk: Chunk dictionary
            
        Returns:
            Metadata dictionary for ChromaDB
        """
        metadata = {
            'source_id': chunk.get('source_id', ''),
            'title': chunk.get('title', ''),
            'authors': '; '.join(chunk.get('authors', [])),
            'year': chunk.get('year', 0),
            'institution': chunk.get('institution', ''),
            'quality_score': chunk.get('quality_score', 0),
            'language': chunk.get('language', 'en'),
            'section': chunk.get('section', ''),
            'chunk_index': chunk.get('chunk_index', 0),
            'token_count': chunk.get('token_count', 0)
        }
        
        # Add translation fields if present
        if 'title_en' in chunk:
            metadata['title_en'] = chunk['title_en']
        if 'title_ms' in chunk:
            metadata['title_ms'] = chunk['title_ms']
        if 'has_translation' in chunk:
            metadata['has_translation'] = chunk['has_translation']
        
        return metadata
    
    def load_chunks_from_file(self, chunks_file: Path = Path("corpus/chunks.jsonl")) -> List[Dict[str, Any]]:
        """
        Load chunks from JSONL file
        
        Args:
            chunks_file: Path to chunks file
            
        Returns:
            List of chunk dictionaries
        """
        if not chunks_file.exists():
            logger.error(f"Chunks file not found: {chunks_file}")
            return []
        
        chunks = []
        with open(chunks_file, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                if line.strip():
                    try:
                        chunk = json.loads(line)
                        chunks.append(chunk)
                    except json.JSONDecodeError as e:
                        logger.error(f"Error parsing line {line_num}: {e}")
                        continue
        
        logger.info(f"Loaded {len(chunks)} chunks from {chunks_file}")
        return chunks
    
    def ingest_chunks(self, chunks_file: Path = Path("corpus/chunks.jsonl")):
        """
        Ingest all chunks into ChromaDB
        
        Args:
            chunks_file: Path to chunks file
        """
        # Load chunks
        chunks = self.load_chunks_from_file(chunks_file)
        if not chunks:
            logger.error("No chunks to ingest")
            return
        
        # Check if collections are available
        if not self.llama2_collection and not self.sentence_collection:
            logger.error("No embedding models available for ingestion")
            return
        
        # Process chunks in batches
        batch_size = min(
            self.settings['embeddings']['llama2']['batch_size'],
            self.settings['embeddings']['sentence_transformers']['batch_size']
        )
        
        self.process_chunks_batch(chunks, batch_size)
        
        # Update collection metadata
        self.update_collection_metadata(len(chunks))
        
        logger.info("Chunk ingestion completed")
    
    def update_collection_metadata(self, total_chunks: int):
        """Update collection metadata with statistics"""
        try:
            # Update LLaMA 2 collection
            if self.llama2_collection:
                self.llama2_collection.modify(
                    metadata={
                        "model": self.settings['embeddings']['llama2']['model'],
                        "dimensions": self.settings['embeddings']['llama2']['dimensions'],
                        "total_documents": total_chunks,
                        "last_updated": str(Path().cwd()),
                        "description": "Bentong Ginger RAG Corpus - LLaMA 2 Embeddings"
                    }
                )
            
            # Update sentence transformers collection
            if self.sentence_collection:
                self.sentence_collection.modify(
                    metadata={
                        "model": self.settings['embeddings']['sentence_transformers']['model'],
                        "dimensions": self.settings['embeddings']['sentence_transformers']['dimensions'],
                        "total_documents": total_chunks,
                        "last_updated": str(Path().cwd()),
                        "description": "Bentong Ginger RAG Corpus - Sentence Transformers Embeddings"
                    }
                )
            
            logger.info("Collection metadata updated")
        
        except Exception as e:
            logger.error(f"Error updating collection metadata: {e}")
    
    def test_retrieval(self, query: str = "What are the effects of gamma irradiation on Bentong ginger?"):
        """
        Test retrieval from both collections
        
        Args:
            query: Test query string
        """
        logger.info(f"Testing retrieval with query: '{query}'")
        
        # Test LLaMA 2 collection
        if self.llama2_collection:
            try:
                results = self.llama2_collection.query(
                    query_texts=[query],
                    n_results=5
                )
                logger.info(f"LLaMA 2 collection results: {len(results['ids'][0])} documents")
                for i, (doc_id, distance) in enumerate(zip(results['ids'][0], results['distances'][0])):
                    logger.info(f"  {i+1}. {doc_id} (distance: {distance:.4f})")
            except Exception as e:
                logger.error(f"Error querying LLaMA 2 collection: {e}")
        
        # Test sentence transformers collection
        if self.sentence_collection:
            try:
                results = self.sentence_collection.query(
                    query_texts=[query],
                    n_results=5
                )
                logger.info(f"Sentence transformers collection results: {len(results['ids'][0])} documents")
                for i, (doc_id, distance) in enumerate(zip(results['ids'][0], results['distances'][0])):
                    logger.info(f"  {i+1}. {doc_id} (distance: {distance:.4f})")
            except Exception as e:
                logger.error(f"Error querying sentence transformers collection: {e}")


def main():
    """Main execution function"""
    logger.info("Starting ChromaDB ingestion process")
    
    try:
        # Initialize ingester
        ingester = ChromaDBIngester()
        
        # Ingest chunks
        ingester.ingest_chunks()
        
        # Test retrieval
        ingester.test_retrieval()
        
        logger.info("ChromaDB ingestion completed")
        
    except Exception as e:
        logger.error(f"Error in main execution: {e}")
        raise


if __name__ == "__main__":
    main()
