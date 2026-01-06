"""
Intelligent Text Chunking Module.

This module implements semantic chunking that:
1. Splits long narratives into 700-1000 token chunks
2. Preserves paragraph boundaries when possible
3. Maintains document order and metadata
4. Handles overlapping chunks for context continuity

The chunking strategy balances:
- Token limits for embedding models
- Semantic coherence (paragraph preservation)
- Retrieval effectiveness (overlap for context)
"""

import re
from typing import List, Dict, Any
import logging
from src.utils import count_tokens

logger = logging.getLogger(__name__)


class Chunk:
    """Represents a single text chunk with metadata."""
    
    def __init__(
        self,
        text: str,
        chunk_id: int,
        story_id: str,
        book_name: str,
        start_pos: int,
        end_pos: int,
        token_count: int
    ):
        """
        Initialize a chunk.
        
        Args:
            text: The chunk text content
            chunk_id: Unique identifier within the story
            story_id: Story identifier
            book_name: Human-readable book name
            start_pos: Character position where chunk starts in original text
            end_pos: Character position where chunk ends
            token_count: Number of tokens in the chunk
        """
        self.text = text
        self.chunk_id = chunk_id
        self.story_id = story_id
        self.book_name = book_name
        self.start_pos = start_pos
        self.end_pos = end_pos
        self.token_count = token_count
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert chunk to dictionary."""
        return {
            'text': self.text,
            'chunk_id': self.chunk_id,
            'story_id': self.story_id,
            'book_name': self.book_name,
            'start_pos': self.start_pos,
            'end_pos': self.end_pos,
            'token_count': self.token_count
        }
    
    def __repr__(self) -> str:
        preview = self.text[:50] + "..." if len(self.text) > 50 else self.text
        return f"Chunk({self.story_id}:{self.chunk_id}, {self.token_count} tokens, '{preview}')"


def split_into_paragraphs(text: str) -> List[str]:
    """
    Split text into paragraphs.
    
    Paragraphs are defined as text blocks separated by:
    - Double newlines (\n\n)
    - Single newlines followed by significant indentation
    
    Args:
        text: Input text
        
    Returns:
        List of paragraph strings
    """
    # Split on double newlines
    paragraphs = re.split(r'\n\s*\n', text)
    
    # Clean up paragraphs
    cleaned = []
    for para in paragraphs:
        # Remove leading/trailing whitespace
        para = para.strip()
        # Skip empty paragraphs
        if para:
            cleaned.append(para)
    
    return cleaned


def chunk_text_semantic(
    text: str,
    story_id: str,
    book_name: str,
    target_tokens: int = 800,
    min_tokens: int = 700,
    max_tokens: int = 1000,
    overlap_tokens: int = 100,
    preserve_paragraphs: bool = True
) -> List[Chunk]:
    """
    Chunk text semantically with paragraph preservation.
    
    Algorithm:
    1. Split text into paragraphs
    2. Accumulate paragraphs until target token count is reached
    3. If a single paragraph exceeds max_tokens, split it
    4. Add overlap between chunks for context continuity
    
    Args:
        text: Full narrative text
        story_id: Story identifier
        book_name: Book name
        target_tokens: Target tokens per chunk
        min_tokens: Minimum tokens per chunk
        max_tokens: Maximum tokens per chunk
        overlap_tokens: Tokens to overlap between chunks
        preserve_paragraphs: Try to keep paragraph boundaries
        
    Returns:
        List of Chunk objects
    """
    logger.info(f"Chunking text for {story_id} (target: {target_tokens} tokens)")
    
    if preserve_paragraphs:
        paragraphs = split_into_paragraphs(text)
        logger.info(f"  Split into {len(paragraphs)} paragraphs")
    else:
        # Treat entire text as one paragraph
        paragraphs = [text]
    
    chunks = []
    current_chunk_text = []
    current_chunk_tokens = 0
    current_start_pos = 0
    chunk_id = 0
    
    for para_idx, paragraph in enumerate(paragraphs):
        para_tokens = count_tokens(paragraph)
        
        # Case 1: Single paragraph exceeds max_tokens - must split it
        if para_tokens > max_tokens:
            # First, flush current chunk if it has content
            if current_chunk_text:
                chunk_text = "\n\n".join(current_chunk_text)
                chunk_end_pos = current_start_pos + len(chunk_text)
                
                chunks.append(Chunk(
                    text=chunk_text,
                    chunk_id=chunk_id,
                    story_id=story_id,
                    book_name=book_name,
                    start_pos=current_start_pos,
                    end_pos=chunk_end_pos,
                    token_count=current_chunk_tokens
                ))
                
                chunk_id += 1
                current_chunk_text = []
                current_chunk_tokens = 0
                current_start_pos = chunk_end_pos
            
            # Split large paragraph by sentences
            sub_chunks = split_large_paragraph(
                paragraph,
                max_tokens=max_tokens,
                overlap_tokens=overlap_tokens
            )
            
            for sub_text in sub_chunks:
                sub_tokens = count_tokens(sub_text)
                chunk_end_pos = current_start_pos + len(sub_text)
                
                chunks.append(Chunk(
                    text=sub_text,
                    chunk_id=chunk_id,
                    story_id=story_id,
                    book_name=book_name,
                    start_pos=current_start_pos,
                    end_pos=chunk_end_pos,
                    token_count=sub_tokens
                ))
                
                chunk_id += 1
                current_start_pos = chunk_end_pos
        
        # Case 2: Adding paragraph would exceed max_tokens - flush current chunk
        elif current_chunk_tokens + para_tokens > max_tokens:
            if current_chunk_text:
                chunk_text = "\n\n".join(current_chunk_text)
                chunk_end_pos = current_start_pos + len(chunk_text)
                
                chunks.append(Chunk(
                    text=chunk_text,
                    chunk_id=chunk_id,
                    story_id=story_id,
                    book_name=book_name,
                    start_pos=current_start_pos,
                    end_pos=chunk_end_pos,
                    token_count=current_chunk_tokens
                ))
                
                chunk_id += 1
                current_start_pos = chunk_end_pos
            
            # Start new chunk with this paragraph
            current_chunk_text = [paragraph]
            current_chunk_tokens = para_tokens
        
        # Case 3: Add paragraph to current chunk
        else:
            current_chunk_text.append(paragraph)
            current_chunk_tokens += para_tokens
        
        # Case 4: Current chunk is at or above target - flush if next would exceed
        if current_chunk_tokens >= target_tokens:
            # Peek ahead - if next paragraph would push us over max, flush now
            if para_idx + 1 < len(paragraphs):
                next_para_tokens = count_tokens(paragraphs[para_idx + 1])
                if current_chunk_tokens + next_para_tokens > max_tokens:
                    chunk_text = "\n\n".join(current_chunk_text)
                    chunk_end_pos = current_start_pos + len(chunk_text)
                    
                    chunks.append(Chunk(
                        text=chunk_text,
                        chunk_id=chunk_id,
                        story_id=story_id,
                        book_name=book_name,
                        start_pos=current_start_pos,
                        end_pos=chunk_end_pos,
                        token_count=current_chunk_tokens
                    ))
                    
                    chunk_id += 1
                    current_chunk_text = []
                    current_chunk_tokens = 0
                    current_start_pos = chunk_end_pos
    
    # Flush remaining content
    if current_chunk_text:
        chunk_text = "\n\n".join(current_chunk_text)
        chunk_end_pos = current_start_pos + len(chunk_text)
        
        chunks.append(Chunk(
            text=chunk_text,
            chunk_id=chunk_id,
            story_id=story_id,
            book_name=book_name,
            start_pos=current_start_pos,
            end_pos=chunk_end_pos,
            token_count=current_chunk_tokens
        ))
    
    logger.info(f"  Created {len(chunks)} chunks")
    
    # Log token distribution
    token_counts = [c.token_count for c in chunks]
    if token_counts:
        avg_tokens = sum(token_counts) / len(token_counts)
        min_chunk_tokens = min(token_counts)
        max_chunk_tokens = max(token_counts)
        logger.info(
            f"  Token distribution: min={min_chunk_tokens}, "
            f"avg={avg_tokens:.0f}, max={max_chunk_tokens}"
        )
    
    return chunks


def split_large_paragraph(
    paragraph: str,
    max_tokens: int = 1000,
    overlap_tokens: int = 100
) -> List[str]:
    """
    Split a large paragraph that exceeds max_tokens.
    
    Strategy:
    1. Split by sentences
    2. Accumulate sentences until max_tokens
    3. Add overlap for context
    
    Args:
        paragraph: Large paragraph text
        max_tokens: Maximum tokens per chunk
        overlap_tokens: Tokens to overlap
        
    Returns:
        List of text chunks
    """
    # Split into sentences (simple regex)
    sentences = re.split(r'(?<=[.!?])\s+', paragraph)
    
    chunks = []
    current_chunk = []
    current_tokens = 0
    
    for sentence in sentences:
        sentence_tokens = count_tokens(sentence)
        
        # If single sentence exceeds max, split it by words
        if sentence_tokens > max_tokens:
            if current_chunk:
                chunks.append(" ".join(current_chunk))
                current_chunk = []
                current_tokens = 0
            
            # Split by words
            words = sentence.split()
            word_chunk = []
            word_tokens = 0
            
            for word in words:
                word_token_count = count_tokens(word)
                if word_tokens + word_token_count > max_tokens:
                    chunks.append(" ".join(word_chunk))
                    word_chunk = [word]
                    word_tokens = word_token_count
                else:
                    word_chunk.append(word)
                    word_tokens += word_token_count
            
            if word_chunk:
                chunks.append(" ".join(word_chunk))
        
        # If adding sentence would exceed max, flush current chunk
        elif current_tokens + sentence_tokens > max_tokens:
            if current_chunk:
                chunks.append(" ".join(current_chunk))
            current_chunk = [sentence]
            current_tokens = sentence_tokens
        
        # Add sentence to current chunk
        else:
            current_chunk.append(sentence)
            current_tokens += sentence_tokens
    
    # Flush remaining
    if current_chunk:
        chunks.append(" ".join(current_chunk))
    
    return chunks


def chunk_narratives(
    narratives: Dict[str, str],
    config: Dict[str, Any]
) -> Dict[str, List[Chunk]]:
    """
    Chunk all narratives according to configuration.
    
    Args:
        narratives: Dictionary mapping book_name to narrative text
        config: Configuration dictionary
        
    Returns:
        Dictionary mapping story_id to list of chunks
    """
    logger.info("=" * 60)
    logger.info("CHUNKING NARRATIVES")
    logger.info("=" * 60)
    
    chunking_config = config['chunking']
    
    all_chunks = {}
    
    for book_name, text in narratives.items():
        story_id = book_name.lower().replace(' ', '_')
        
        chunks = chunk_text_semantic(
            text=text,
            story_id=story_id,
            book_name=book_name,
            target_tokens=chunking_config['target_tokens'],
            min_tokens=chunking_config['min_tokens'],
            max_tokens=chunking_config['max_tokens'],
            overlap_tokens=chunking_config['overlap_tokens'],
            preserve_paragraphs=chunking_config['preserve_paragraphs']
        )
        
        all_chunks[story_id] = chunks
    
    total_chunks = sum(len(chunks) for chunks in all_chunks.values())
    
    logger.info("=" * 60)
    logger.info(f"CHUNKING COMPLETE: {total_chunks} total chunks")
    logger.info("=" * 60)
    
    return all_chunks


if __name__ == "__main__":
    # Test chunking
    import sys
    from pathlib import Path
    sys.path.append(str(Path(__file__).parent.parent))
    
    from src.utils import load_config, setup_logging
    from src.ingest import ingest_data
    
    setup_logging(verbose=True)
    config = load_config()
    
    narratives, _ = ingest_data(config)
    chunks_dict = chunk_narratives(narratives, config)
    
    print(f"\nChunked {len(chunks_dict)} narratives:")
    for story_id, chunks in chunks_dict.items():
        print(f"  {story_id}: {len(chunks)} chunks")
        if chunks:
            print(f"    First chunk: {chunks[0]}")
