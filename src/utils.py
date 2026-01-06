"""
Utility functions for the Pathway Narrative Reasoning System.

Provides common helper functions for:
- Configuration loading
- Logging
- Token counting
- File I/O
- Data validation
"""

import os
import yaml
import logging
from pathlib import Path
from typing import Dict, Any, List
import tiktoken
from dotenv import load_dotenv


def setup_logging(verbose: bool = True) -> logging.Logger:
    """
    Configure logging for the application.
    
    Args:
        verbose: If True, set log level to INFO; otherwise WARNING
        
    Returns:
        Configured logger instance
    """
    log_level = logging.INFO if verbose else logging.WARNING
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    return logging.getLogger(__name__)


def load_config(config_path: str = "config.yaml") -> Dict[str, Any]:
    """
    Load configuration from YAML file.
    
    Args:
        config_path: Path to config.yaml file
        
    Returns:
        Dictionary containing configuration parameters
        
    Raises:
        FileNotFoundError: If config file doesn't exist
        yaml.YAMLError: If config file is malformed
    """
    config_file = Path(config_path)
    
    if not config_file.exists():
        raise FileNotFoundError(f"Configuration file not found: {config_path}")
    
    with open(config_file, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    
    return config


def load_environment() -> None:
    """
    Load environment variables from .env file.
    Validates that required API keys are present.
    
    Raises:
        ValueError: If required environment variables are missing
    """
    load_dotenv()
    
    # Check for required API key
    api_key = os.getenv('OPENAI_API_KEY')
    if not api_key or api_key == 'your_openai_api_key_here':
        raise ValueError(
            "OPENAI_API_KEY not found or not set in .env file. "
            "Please copy .env.example to .env and add your API key."
        )


def count_tokens(text: str, model: str = "gpt-4") -> int:
    """
    Count the number of tokens in a text string.
    
    Args:
        text: Input text to count tokens for
        model: Model name to use for tokenization
        
    Returns:
        Number of tokens in the text
    """
    try:
        encoding = tiktoken.encoding_for_model(model)
    except KeyError:
        # Fallback to cl100k_base encoding (used by gpt-4, gpt-3.5-turbo)
        encoding = tiktoken.get_encoding("cl100k_base")
    
    return len(encoding.encode(text))


def ensure_directory(path: str) -> Path:
    """
    Ensure a directory exists, creating it if necessary.
    
    Args:
        path: Directory path to ensure exists
        
    Returns:
        Path object for the directory
    """
    dir_path = Path(path)
    dir_path.mkdir(parents=True, exist_ok=True)
    return dir_path


def read_text_file(file_path: str) -> str:
    """
    Read a text file with proper encoding handling.
    
    Args:
        file_path: Path to text file
        
    Returns:
        Contents of the file as a string
        
    Raises:
        FileNotFoundError: If file doesn't exist
    """
    path = Path(file_path)
    
    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")
    
    # Try UTF-8 first, fall back to latin-1 if needed
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return f.read()
    except UnicodeDecodeError:
        with open(path, 'r', encoding='latin-1') as f:
            return f.read()


def validate_data_structure(config: Dict[str, Any]) -> None:
    """
    Validate that required data directories and files exist.
    
    Args:
        config: Configuration dictionary
        
    Raises:
        FileNotFoundError: If required paths don't exist
    """
    # Check narratives directory
    narratives_dir = Path(config['data']['narratives_dir'])
    if not narratives_dir.exists():
        raise FileNotFoundError(
            f"Narratives directory not found: {narratives_dir}\n"
            f"Please create it and add your narrative .txt files."
        )
    
    # Check backstories file
    backstories_file = Path(config['data']['backstories_file'])
    if not backstories_file.exists():
        raise FileNotFoundError(
            f"Backstories file not found: {backstories_file}\n"
            f"Please add your backstories CSV file."
        )
    
    # Ensure output directories exist
    ensure_directory(config['data']['output_dir'])
    ensure_directory(config['data']['cache_dir'])


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """
    Truncate text to a maximum length for display.
    
    Args:
        text: Text to truncate
        max_length: Maximum length before truncation
        suffix: Suffix to add when truncated
        
    Returns:
        Truncated text
    """
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix


def format_evidence(chunks: List[Dict[str, Any]], max_chunks: int = 3) -> str:
    """
    Format retrieved chunks as evidence text.
    
    Args:
        chunks: List of chunk dictionaries with 'text' and 'score' keys
        max_chunks: Maximum number of chunks to include
        
    Returns:
        Formatted evidence string
    """
    if not chunks:
        return "No evidence found."
    
    evidence_parts = []
    for i, chunk in enumerate(chunks[:max_chunks], 1):
        score = chunk.get('score', 0.0)
        text = chunk.get('text', '')
        evidence_parts.append(
            f"[Evidence {i}] (relevance: {score:.3f})\n{text}\n"
        )
    
    return "\n".join(evidence_parts)


def safe_filename(text: str, max_length: int = 50) -> str:
    """
    Convert text to a safe filename.
    
    Args:
        text: Text to convert
        max_length: Maximum filename length
        
    Returns:
        Safe filename string
    """
    # Remove or replace unsafe characters
    safe = "".join(c if c.isalnum() or c in (' ', '-', '_') else '_' for c in text)
    # Replace spaces with underscores
    safe = safe.replace(' ', '_')
    # Truncate if too long
    if len(safe) > max_length:
        safe = safe[:max_length]
    # Remove trailing underscores
    return safe.rstrip('_').lower()


class ProgressTracker:
    """Simple progress tracker for batch operations."""
    
    def __init__(self, total: int, description: str = "Processing"):
        """
        Initialize progress tracker.
        
        Args:
            total: Total number of items to process
            description: Description of the operation
        """
        self.total = total
        self.current = 0
        self.description = description
        self.logger = logging.getLogger(__name__)
    
    def update(self, increment: int = 1) -> None:
        """
        Update progress.
        
        Args:
            increment: Number of items completed
        """
        self.current += increment
        percentage = (self.current / self.total) * 100 if self.total > 0 else 0
        self.logger.info(
            f"{self.description}: {self.current}/{self.total} ({percentage:.1f}%)"
        )
    
    def finish(self) -> None:
        """Mark progress as complete."""
        self.logger.info(f"{self.description}: Complete!")


def batch_items(items: List[Any], batch_size: int) -> List[List[Any]]:
    """
    Split items into batches.
    
    Args:
        items: List of items to batch
        batch_size: Size of each batch
        
    Returns:
        List of batches
    """
    batches = []
    for i in range(0, len(items), batch_size):
        batches.append(items[i:i + batch_size])
    return batches
