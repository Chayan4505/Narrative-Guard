"""
Embedding Generation Module.

This module:
1. Generates embeddings for text chunks using OpenAI's embedding API
2. Caches embeddings to disk for efficiency
3. Handles batching and rate limiting
4. Builds a FAISS vector index for fast similarity search

Uses OpenAI's text-embedding-3-small model (1536 dimensions).
"""

import os
import json
import pickle
import time
from pathlib import Path
from typing import List, Dict, Any, Optional
import logging

import numpy as np
import faiss
from openai import OpenAI

from src.chunk import Chunk
from src.utils import batch_items, ensure_directory

logger = logging.getLogger(__name__)


class EmbeddingCache:
    """Cache for storing and retrieving embeddings."""
    
    def __init__(self, cache_dir: str):
        """
        Initialize embedding cache.
        
        Args:
            cache_dir: Directory to store cache files
        """
        self.cache_dir = Path(cache_dir)
        ensure_directory(self.cache_dir)
        self.cache_file = self.cache_dir / "embeddings_cache.pkl"
        self.metadata_file = self.cache_dir / "embeddings_metadata.json"
        
        # Load existing cache
        self.cache = self._load_cache()
        self.metadata = self._load_metadata()
    
    def _load_cache(self) -> Dict[str, np.ndarray]:
        """Load cache from disk."""
        if self.cache_file.exists():
            try:
                with open(self.cache_file, 'rb') as f:
                    cache = pickle.load(f)
                logger.info(f"Loaded {len(cache)} embeddings from cache")
                return cache
            except Exception as e:
                logger.warning(f"Failed to load cache: {e}")
                return {}
        return {}
    
    def _load_metadata(self) -> Dict[str, Any]:
        """Load metadata from disk."""
        if self.metadata_file.exists():
            try:
                with open(self.metadata_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                logger.warning(f"Failed to load metadata: {e}")
                return {}
        return {}
    
    def save(self) -> None:
        """Save cache and metadata to disk."""
        try:
            with open(self.cache_file, 'wb') as f:
                pickle.dump(self.cache, f)
            
            with open(self.metadata_file, 'w') as f:
                json.dump(self.metadata, f, indent=2)
            
            logger.info(f"Saved {len(self.cache)} embeddings to cache")
        except Exception as e:
            logger.error(f"Failed to save cache: {e}")
    
    def get(self, key: str) -> Optional[np.ndarray]:
        """Get embedding from cache."""
        return self.cache.get(key)
    
    def set(self, key: str, embedding: np.ndarray) -> None:
        """Store embedding in cache."""
        self.cache[key] = embedding
    
    def get_cache_key(self, chunk: Chunk) -> str:
        """Generate cache key for a chunk."""
        # Use story_id and chunk_id as key
        return f"{chunk.story_id}:{chunk.chunk_id}"


class EmbeddingGenerator:
    """Generate embeddings using OpenAI API."""
    
    def __init__(
        self,
        model: str = "text-embedding-3-small",
        cache_dir: Optional[str] = None,
        batch_size: int = 100
    ):
        """
        Initialize embedding generator.
        
        Args:
            model: OpenAI embedding model name
            cache_dir: Directory for caching embeddings
            batch_size: Number of texts to embed in one API call
        """
        self.model = model
        self.batch_size = batch_size
        self.client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
        
        # Initialize cache
        self.cache = EmbeddingCache(cache_dir) if cache_dir else None
        
        logger.info(f"Initialized EmbeddingGenerator with model: {model}")
    
    def embed_text(self, text: str) -> np.ndarray:
        """
        Embed a single text.
        
        Args:
            text: Text to embed
            
        Returns:
            Embedding vector as numpy array
        """
        try:
            response = self.client.embeddings.create(
                model=self.model,
                input=text
            )
            embedding = np.array(response.data[0].embedding, dtype=np.float32)
            return embedding
        except Exception as e:
            logger.error(f"Failed to embed text: {e}")
            raise
    
    def embed_batch(self, texts: List[str]) -> List[np.ndarray]:
        """
        Embed a batch of texts.
        
        Args:
            texts: List of texts to embed
            
        Returns:
            List of embedding vectors
        """
        try:
            response = self.client.embeddings.create(
                model=self.model,
                input=texts
            )
            embeddings = [
                np.array(item.embedding, dtype=np.float32)
                for item in response.data
            ]
            return embeddings
        except Exception as e:
            logger.error(f"Failed to embed batch: {e}")
            raise
    
    def embed_chunks(
        self,
        chunks: List[Chunk],
        use_cache: bool = True
    ) -> Dict[str, np.ndarray]:
        """
        Embed a list of chunks with caching.
        
        Args:
            chunks: List of Chunk objects
            use_cache: Whether to use cached embeddings
            
        Returns:
            Dictionary mapping chunk cache key to embedding
        """
        logger.info(f"Embedding {len(chunks)} chunks")
        
        embeddings = {}
        chunks_to_embed = []
        chunk_keys = []
        
        # Check cache
        for chunk in chunks:
            cache_key = self.cache.get_cache_key(chunk) if self.cache else None
            
            if use_cache and self.cache and cache_key:
                cached_embedding = self.cache.get(cache_key)
                if cached_embedding is not None:
                    embeddings[cache_key] = cached_embedding
                    continue
            
            # Need to embed this chunk
            chunks_to_embed.append(chunk)
            if cache_key:
                chunk_keys.append(cache_key)
        
        if chunks_to_embed:
            logger.info(
                f"  {len(embeddings)} from cache, "
                f"{len(chunks_to_embed)} to embed"
            )
            
            # Batch the chunks
            batches = batch_items(chunks_to_embed, self.batch_size)
            
            for batch_idx, batch in enumerate(batches):
                logger.info(
                    f"  Embedding batch {batch_idx + 1}/{len(batches)} "
                    f"({len(batch)} chunks)"
                )
                
                # Extract texts
                texts = [chunk.text for chunk in batch]
                
                # Embed batch
                try:
                    batch_embeddings = self.embed_batch(texts)
                    
                    # Store embeddings
                    for i, chunk in enumerate(batch):
                        cache_key = chunk_keys[batch_idx * self.batch_size + i]
                        embedding = batch_embeddings[i]
                        embeddings[cache_key] = embedding
                        
                        # Update cache
                        if self.cache:
                            self.cache.set(cache_key, embedding)
                    
                    # Rate limiting - small delay between batches
                    if batch_idx < len(batches) - 1:
                        time.sleep(0.5)
                
                except Exception as e:
                    logger.error(f"Failed to embed batch {batch_idx}: {e}")
                    # Continue with next batch
                    continue
            
            # Save cache
            if self.cache:
                self.cache.save()
        else:
            logger.info("  All embeddings loaded from cache")
        
        logger.info(f"  Successfully embedded {len(embeddings)} chunks")
        
        return embeddings


class VectorStore:
    """FAISS-based vector store for similarity search."""
    
    def __init__(self, dimension: int = 1536):
        """
        Initialize vector store.
        
        Args:
            dimension: Embedding dimension
        """
        self.dimension = dimension
        self.index = faiss.IndexFlatIP(dimension)  # Inner product (cosine similarity)
        self.chunks = []  # Store chunk objects
        self.chunk_keys = []  # Store cache keys
        
        logger.info(f"Initialized VectorStore with dimension: {dimension}")
    
    def add_chunks(
        self,
        chunks: List[Chunk],
        embeddings: Dict[str, np.ndarray],
        cache: EmbeddingCache
    ) -> None:
        """
        Add chunks and their embeddings to the index.
        
        Args:
            chunks: List of Chunk objects
            embeddings: Dictionary mapping cache key to embedding
            cache: EmbeddingCache instance for generating keys
        """
        logger.info(f"Adding {len(chunks)} chunks to vector store")
        
        vectors = []
        
        for chunk in chunks:
            cache_key = cache.get_cache_key(chunk)
            
            if cache_key in embeddings:
                embedding = embeddings[cache_key]
                
                # Normalize for cosine similarity
                norm = np.linalg.norm(embedding)
                if norm > 0:
                    embedding = embedding / norm
                
                vectors.append(embedding)
                self.chunks.append(chunk)
                self.chunk_keys.append(cache_key)
            else:
                logger.warning(f"No embedding found for chunk: {cache_key}")
        
        if vectors:
            # Convert to numpy array
            vectors_array = np.array(vectors, dtype=np.float32)
            
            # Add to FAISS index
            self.index.add(vectors_array)
            
            logger.info(f"  Added {len(vectors)} vectors to index")
            logger.info(f"  Total vectors in index: {self.index.ntotal}")
    
    def search(
        self,
        query_embedding: np.ndarray,
        top_k: int = 5,
        story_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Search for similar chunks.
        
        Args:
            query_embedding: Query embedding vector
            top_k: Number of results to return
            story_id: Optional filter by story_id
            
        Returns:
            List of dictionaries with 'chunk' and 'score' keys
        """
        # Normalize query
        norm = np.linalg.norm(query_embedding)
        if norm > 0:
            query_embedding = query_embedding / norm
        
        # Search
        query_vector = np.array([query_embedding], dtype=np.float32)
        
        # Get more results if filtering by story_id
        search_k = top_k * 10 if story_id else top_k
        
        scores, indices = self.index.search(query_vector, min(search_k, self.index.ntotal))
        
        # Build results
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < len(self.chunks):
                chunk = self.chunks[idx]
                
                # Filter by story_id if specified
                if story_id and chunk.story_id != story_id:
                    continue
                
                results.append({
                    'chunk': chunk,
                    'score': float(score),
                    'text': chunk.text
                })
                
                if len(results) >= top_k:
                    break
        
        return results


def build_vector_store(
    chunks_dict: Dict[str, List[Chunk]],
    config: Dict[str, Any]
) -> tuple[VectorStore, EmbeddingGenerator]:
    """
    Build vector store from chunks.
    
    Args:
        chunks_dict: Dictionary mapping story_id to list of chunks
        config: Configuration dictionary
        
    Returns:
        Tuple of (VectorStore, EmbeddingGenerator)
    """
    logger.info("=" * 60)
    logger.info("BUILDING VECTOR STORE")
    logger.info("=" * 60)
    
    embedding_config = config['embedding']
    
    # Initialize embedding generator
    generator = EmbeddingGenerator(
        model=embedding_config['model'],
        cache_dir=config['data']['cache_dir'] if embedding_config['cache_embeddings'] else None,
        batch_size=embedding_config['batch_size']
    )
    
    # Flatten all chunks
    all_chunks = []
    for chunks in chunks_dict.values():
        all_chunks.extend(chunks)
    
    logger.info(f"Total chunks to embed: {len(all_chunks)}")
    
    # Generate embeddings
    embeddings = generator.embed_chunks(
        all_chunks,
        use_cache=embedding_config['cache_embeddings']
    )
    
    # Build vector store
    vector_store = VectorStore(dimension=embedding_config['dimension'])
    vector_store.add_chunks(all_chunks, embeddings, generator.cache)
    
    logger.info("=" * 60)
    logger.info("VECTOR STORE BUILT")
    logger.info("=" * 60)
    
    return vector_store, generator


if __name__ == "__main__":
    # Test embedding
    import sys
    from pathlib import Path
    sys.path.append(str(Path(__file__).parent.parent))
    
    from src.utils import load_config, setup_logging, load_environment
    from src.ingest import ingest_data
    from src.chunk import chunk_narratives
    
    setup_logging(verbose=True)
    load_environment()
    config = load_config()
    
    narratives, _ = ingest_data(config)
    chunks_dict = chunk_narratives(narratives, config)
    
    vector_store, generator = build_vector_store(chunks_dict, config)
    
    print(f"\nVector store contains {vector_store.index.ntotal} vectors")
