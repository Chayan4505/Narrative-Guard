"""
Retrieval Module.

This module provides evidence retrieval functionality:
1. Embed queries (claims) using the same embedding model
2. Search vector store for relevant chunks
3. Return top-K most similar chunks with relevance scores
4. Filter by story_id to ensure evidence comes from correct narrative
"""

from typing import List, Dict, Any
import logging

from src.embed import VectorStore, EmbeddingGenerator

logger = logging.getLogger(__name__)


class EvidenceRetriever:
    """Retrieve relevant evidence chunks for claims."""
    
    def __init__(
        self,
        vector_store: VectorStore,
        embedding_generator: EmbeddingGenerator,
        top_k: int = 5,
        similarity_threshold: float = 0.3
    ):
        """
        Initialize evidence retriever.
        
        Args:
            vector_store: VectorStore instance
            embedding_generator: EmbeddingGenerator instance
            top_k: Number of chunks to retrieve per query
            similarity_threshold: Minimum similarity score
        """
        self.vector_store = vector_store
        self.embedding_generator = embedding_generator
        self.top_k = top_k
        self.similarity_threshold = similarity_threshold
        
        logger.info(
            f"Initialized EvidenceRetriever (top_k={top_k}, "
            f"threshold={similarity_threshold})"
        )
    
    def retrieve(
        self,
        query: str,
        story_id: str,
        top_k: int = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieve relevant chunks for a query.
        
        Args:
            query: Query text (e.g., a claim from backstory)
            story_id: Story identifier to filter results
            top_k: Override default top_k
            
        Returns:
            List of dictionaries with keys:
            - 'text': Chunk text
            - 'score': Relevance score
            - 'chunk': Chunk object
        """
        k = top_k if top_k is not None else self.top_k
        
        logger.debug(f"Retrieving evidence for query: {query[:100]}...")
        
        # Embed query
        query_embedding = self.embedding_generator.embed_text(query)
        
        # Search vector store
        results = self.vector_store.search(
            query_embedding=query_embedding,
            top_k=k,
            story_id=story_id
        )
        
        # Filter by similarity threshold
        filtered_results = [
            r for r in results
            if r['score'] >= self.similarity_threshold
        ]
        
        logger.debug(
            f"  Retrieved {len(filtered_results)} chunks "
            f"(threshold={self.similarity_threshold})"
        )
        
        return filtered_results
    
    def retrieve_for_claims(
        self,
        claims: List[str],
        story_id: str,
        top_k_per_claim: int = None
    ) -> Dict[str, List[Dict[str, Any]]]:
        """
        Retrieve evidence for multiple claims.
        
        Args:
            claims: List of claim texts
            story_id: Story identifier
            top_k_per_claim: Number of chunks per claim
            
        Returns:
            Dictionary mapping claim to list of evidence chunks
        """
        logger.info(f"Retrieving evidence for {len(claims)} claims")
        
        evidence_map = {}
        
        for i, claim in enumerate(claims, 1):
            logger.debug(f"  Claim {i}/{len(claims)}: {claim[:80]}...")
            
            evidence = self.retrieve(
                query=claim,
                story_id=story_id,
                top_k=top_k_per_claim
            )
            
            evidence_map[claim] = evidence
        
        logger.info(f"  Retrieved evidence for all {len(claims)} claims")
        
        return evidence_map
    
    def format_evidence_context(
        self,
        evidence_chunks: List[Dict[str, Any]],
        max_chunks: int = 5
    ) -> str:
        """
        Format evidence chunks as context for LLM.
        
        Args:
            evidence_chunks: List of evidence dictionaries
            max_chunks: Maximum chunks to include
            
        Returns:
            Formatted context string
        """
        if not evidence_chunks:
            return "No relevant evidence found in the narrative."
        
        context_parts = []
        
        for i, evidence in enumerate(evidence_chunks[:max_chunks], 1):
            score = evidence['score']
            text = evidence['text']
            
            context_parts.append(
                f"[Evidence {i}] (Relevance: {score:.3f})\n{text}"
            )
        
        return "\n\n".join(context_parts)


def create_retriever(
    vector_store: VectorStore,
    embedding_generator: EmbeddingGenerator,
    config: Dict[str, Any]
) -> EvidenceRetriever:
    """
    Create evidence retriever from configuration.
    
    Args:
        vector_store: VectorStore instance
        embedding_generator: EmbeddingGenerator instance
        config: Configuration dictionary
        
    Returns:
        EvidenceRetriever instance
    """
    retrieval_config = config['retrieval']
    
    retriever = EvidenceRetriever(
        vector_store=vector_store,
        embedding_generator=embedding_generator,
        top_k=retrieval_config['top_k'],
        similarity_threshold=retrieval_config['similarity_threshold']
    )
    
    return retriever


if __name__ == "__main__":
    # Test retrieval
    import sys
    from pathlib import Path
    sys.path.append(str(Path(__file__).parent.parent))
    
    from src.utils import load_config, setup_logging, load_environment
    from src.ingest import ingest_data
    from src.chunk import chunk_narratives
    from src.embed import build_vector_store
    
    setup_logging(verbose=True)
    load_environment()
    config = load_config()
    
    narratives, _ = ingest_data(config)
    chunks_dict = chunk_narratives(narratives, config)
    vector_store, generator = build_vector_store(chunks_dict, config)
    
    retriever = create_retriever(vector_store, generator, config)
    
    # Test query
    test_query = "Jacques Paganel studied geography and maps"
    story_id = "in_search_of_the_castaways"
    
    results = retriever.retrieve(test_query, story_id)
    
    print(f"\nQuery: {test_query}")
    print(f"Story: {story_id}")
    print(f"\nFound {len(results)} relevant chunks:")
    
    for i, result in enumerate(results[:3], 1):
        print(f"\n[{i}] Score: {result['score']:.3f}")
        print(f"Text: {result['text'][:200]}...")
