"""
Reasoning Module.

This module handles:
1. Claim Extraction: Decompose backstory into atomic verifiable claims
2. Claim Verification: Classify each claim as SUPPORT/CONTRADICT/NEUTRAL
3. Evidence-based reasoning using retrieved narrative chunks

Uses LLM (GPT-4o-mini) for both extraction and verification.
"""

import os
import json
from typing import List, Dict, Any, Tuple
import logging
from openai import OpenAI

from src.retrieve import EvidenceRetriever

logger = logging.getLogger(__name__)


# Prompt templates
CLAIM_EXTRACTION_PROMPT = """You are an expert at analyzing character backstories and extracting verifiable factual claims.

Given a character backstory, extract ALL atomic factual claims that can be independently verified against a narrative.

Each claim should be:
1. A single, specific factual statement
2. Independently verifiable (not dependent on other claims)
3. Concrete (not vague or interpretive)
4. About events, relationships, locations, or character attributes

BACKSTORY:
{backstory}

Extract the claims as a JSON list of strings. Each string should be one atomic claim.

Example format:
["Claim 1 text here", "Claim 2 text here", "Claim 3 text here"]

Return ONLY the JSON list, no other text.
"""


CLAIM_VERIFICATION_PROMPT = """You are an expert at verifying factual claims against narrative evidence.

Given a CLAIM about a character and EVIDENCE from the narrative, determine if the evidence:
- SUPPORTS the claim (evidence confirms or is consistent with the claim)
- CONTRADICTS the claim (evidence directly conflicts with the claim)
- NEUTRAL (evidence is insufficient or irrelevant to the claim)

Be precise and evidence-based. Only mark CONTRADICT if there is a clear, direct contradiction.

CLAIM:
{claim}

EVIDENCE FROM NARRATIVE:
{evidence}

Analyze the evidence and respond in JSON format:
{{
  "verdict": "SUPPORT" or "CONTRADICT" or "NEUTRAL",
  "reasoning": "Brief explanation of why this verdict was chosen, citing specific evidence"
}}

Return ONLY the JSON object, no other text.
"""


class ClaimExtractor:
    """Extract atomic claims from backstories using LLM."""
    
    def __init__(
        self,
        model: str = "gpt-4o-mini",
        temperature: float = 0.0,
        max_tokens: int = 2000
    ):
        """
        Initialize claim extractor.
        
        Args:
            model: OpenAI model name
            temperature: Sampling temperature
            max_tokens: Maximum response tokens
        """
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
        
        logger.info(f"Initialized ClaimExtractor with model: {model}")
    
    def extract_claims(self, backstory: str) -> List[str]:
        """
        Extract atomic claims from a backstory.
        
        Args:
            backstory: Character backstory text
            
        Returns:
            List of claim strings
        """
        logger.debug(f"Extracting claims from backstory: {backstory[:100]}...")
        
        # Build prompt
        prompt = CLAIM_EXTRACTION_PROMPT.format(backstory=backstory)
        
        try:
            # Call LLM
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a precise claim extraction system. Return only valid JSON."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )
            
            # Parse response
            content = response.choices[0].message.content.strip()
            
            # Extract JSON (handle markdown code blocks)
            if content.startswith("```"):
                # Remove markdown code block
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]
                content = content.strip()
            
            claims = json.loads(content)
            
            if not isinstance(claims, list):
                logger.error(f"Expected list of claims, got: {type(claims)}")
                return []
            
            logger.debug(f"  Extracted {len(claims)} claims")
            
            return claims
        
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse claims JSON: {e}")
            logger.error(f"Response content: {content}")
            return []
        
        except Exception as e:
            logger.error(f"Failed to extract claims: {e}")
            return []


class ClaimVerifier:
    """Verify claims against narrative evidence using LLM."""
    
    def __init__(
        self,
        model: str = "gpt-4o-mini",
        temperature: float = 0.0,
        max_tokens: int = 1000
    ):
        """
        Initialize claim verifier.
        
        Args:
            model: OpenAI model name
            temperature: Sampling temperature
            max_tokens: Maximum response tokens
        """
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
        
        logger.info(f"Initialized ClaimVerifier with model: {model}")
    
    def verify_claim(
        self,
        claim: str,
        evidence_chunks: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Verify a claim against evidence.
        
        Args:
            claim: Claim text
            evidence_chunks: List of evidence dictionaries
            
        Returns:
            Dictionary with keys:
            - 'verdict': SUPPORT/CONTRADICT/NEUTRAL
            - 'reasoning': Explanation
            - 'evidence_used': Evidence text
        """
        logger.debug(f"Verifying claim: {claim[:80]}...")
        
        # Format evidence
        if not evidence_chunks:
            evidence_text = "No relevant evidence found in the narrative."
        else:
            evidence_parts = []
            for i, chunk in enumerate(evidence_chunks[:5], 1):
                score = chunk.get('score', 0.0)
                text = chunk.get('text', '')
                evidence_parts.append(
                    f"[Evidence {i}] (Relevance: {score:.3f})\n{text}"
                )
            evidence_text = "\n\n".join(evidence_parts)
        
        # Build prompt
        prompt = CLAIM_VERIFICATION_PROMPT.format(
            claim=claim,
            evidence=evidence_text
        )
        
        try:
            # Call LLM
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a precise fact-checking system. Return only valid JSON."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )
            
            # Parse response
            content = response.choices[0].message.content.strip()
            
            # Extract JSON (handle markdown code blocks)
            if content.startswith("```"):
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]
                content = content.strip()
            
            result = json.loads(content)
            
            # Validate result
            if 'verdict' not in result or 'reasoning' not in result:
                logger.error(f"Invalid verification result: {result}")
                return {
                    'verdict': 'NEUTRAL',
                    'reasoning': 'Failed to parse LLM response',
                    'evidence_used': evidence_text
                }
            
            # Ensure verdict is valid
            if result['verdict'] not in ['SUPPORT', 'CONTRADICT', 'NEUTRAL']:
                logger.warning(f"Invalid verdict: {result['verdict']}, defaulting to NEUTRAL")
                result['verdict'] = 'NEUTRAL'
            
            result['evidence_used'] = evidence_text
            
            logger.debug(f"  Verdict: {result['verdict']}")
            
            return result
        
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse verification JSON: {e}")
            logger.error(f"Response content: {content}")
            return {
                'verdict': 'NEUTRAL',
                'reasoning': f'JSON parse error: {str(e)}',
                'evidence_used': evidence_text
            }
        
        except Exception as e:
            logger.error(f"Failed to verify claim: {e}")
            return {
                'verdict': 'NEUTRAL',
                'reasoning': f'Verification error: {str(e)}',
                'evidence_used': evidence_text
            }


class ReasoningEngine:
    """Orchestrate claim extraction and verification."""
    
    def __init__(
        self,
        claim_extractor: ClaimExtractor,
        claim_verifier: ClaimVerifier,
        evidence_retriever: EvidenceRetriever
    ):
        """
        Initialize reasoning engine.
        
        Args:
            claim_extractor: ClaimExtractor instance
            claim_verifier: ClaimVerifier instance
            evidence_retriever: EvidenceRetriever instance
        """
        self.claim_extractor = claim_extractor
        self.claim_verifier = claim_verifier
        self.evidence_retriever = evidence_retriever
        
        logger.info("Initialized ReasoningEngine")
    
    def process_backstory(
        self,
        backstory: str,
        story_id: str,
        backstory_id: int
    ) -> Dict[str, Any]:
        """
        Process a backstory: extract claims and verify each.
        
        Args:
            backstory: Backstory text
            story_id: Story identifier
            backstory_id: Backstory ID
            
        Returns:
            Dictionary with:
            - 'backstory_id': ID
            - 'claims': List of claim texts
            - 'verifications': List of verification results
            - 'summary': Overall summary
        """
        logger.info(f"Processing backstory {backstory_id} for {story_id}")
        
        # Step 1: Extract claims
        logger.info("  Step 1: Extracting claims...")
        claims = self.claim_extractor.extract_claims(backstory)
        
        if not claims:
            logger.warning("  No claims extracted!")
            return {
                'backstory_id': backstory_id,
                'claims': [],
                'verifications': [],
                'summary': 'No claims could be extracted from backstory',
                'verdict_counts': {'SUPPORT': 0, 'CONTRADICT': 0, 'NEUTRAL': 0}
            }
        
        logger.info(f"  Extracted {len(claims)} claims")
        
        # Step 2: Retrieve evidence for each claim
        logger.info("  Step 2: Retrieving evidence...")
        evidence_map = self.evidence_retriever.retrieve_for_claims(
            claims=claims,
            story_id=story_id
        )
        
        # Step 3: Verify each claim
        logger.info("  Step 3: Verifying claims...")
        verifications = []
        
        for i, claim in enumerate(claims, 1):
            logger.info(f"    Verifying claim {i}/{len(claims)}")
            
            evidence = evidence_map.get(claim, [])
            
            verification = self.claim_verifier.verify_claim(
                claim=claim,
                evidence_chunks=evidence
            )
            
            verifications.append({
                'claim': claim,
                'verdict': verification['verdict'],
                'reasoning': verification['reasoning'],
                'evidence_count': len(evidence)
            })
        
        # Step 4: Summarize
        verdict_counts = {
            'SUPPORT': sum(1 for v in verifications if v['verdict'] == 'SUPPORT'),
            'CONTRADICT': sum(1 for v in verifications if v['verdict'] == 'CONTRADICT'),
            'NEUTRAL': sum(1 for v in verifications if v['verdict'] == 'NEUTRAL')
        }
        
        summary = (
            f"Verified {len(claims)} claims: "
            f"{verdict_counts['SUPPORT']} SUPPORT, "
            f"{verdict_counts['CONTRADICT']} CONTRADICT, "
            f"{verdict_counts['NEUTRAL']} NEUTRAL"
        )
        
        logger.info(f"  {summary}")
        
        return {
            'backstory_id': backstory_id,
            'claims': claims,
            'verifications': verifications,
            'summary': summary,
            'verdict_counts': verdict_counts
        }


def create_reasoning_engine(
    evidence_retriever: EvidenceRetriever,
    config: Dict[str, Any]
) -> ReasoningEngine:
    """
    Create reasoning engine from configuration.
    
    Args:
        evidence_retriever: EvidenceRetriever instance
        config: Configuration dictionary
        
    Returns:
        ReasoningEngine instance
    """
    llm_config = config['llm']
    
    claim_extractor = ClaimExtractor(
        model=llm_config['model'],
        temperature=llm_config['temperature'],
        max_tokens=llm_config['max_tokens']
    )
    
    claim_verifier = ClaimVerifier(
        model=llm_config['model'],
        temperature=llm_config['temperature'],
        max_tokens=llm_config['max_tokens']
    )
    
    reasoning_engine = ReasoningEngine(
        claim_extractor=claim_extractor,
        claim_verifier=claim_verifier,
        evidence_retriever=evidence_retriever
    )
    
    return reasoning_engine


if __name__ == "__main__":
    # Test reasoning
    import sys
    from pathlib import Path
    sys.path.append(str(Path(__file__).parent.parent))
    
    from src.utils import load_config, setup_logging, load_environment
    from src.ingest import ingest_data
    from src.chunk import chunk_narratives
    from src.embed import build_vector_store
    from src.retrieve import create_retriever
    
    setup_logging(verbose=True)
    load_environment()
    config = load_config()
    
    narratives, backstories = ingest_data(config)
    chunks_dict = chunk_narratives(narratives, config)
    vector_store, generator = build_vector_store(chunks_dict, config)
    retriever = create_retriever(vector_store, generator, config)
    
    reasoning_engine = create_reasoning_engine(retriever, config)
    
    # Test with first backstory
    test_row = backstories.iloc[0]
    result = reasoning_engine.process_backstory(
        backstory=test_row['content'],
        story_id=test_row['matched_book_name'].lower().replace(' ', '_'),
        backstory_id=test_row['id']
    )
    
    print(f"\nBackstory ID: {result['backstory_id']}")
    print(f"Summary: {result['summary']}")
    print(f"\nClaims and Verdicts:")
    for i, v in enumerate(result['verifications'][:3], 1):
        print(f"\n[{i}] {v['claim']}")
        print(f"    Verdict: {v['verdict']}")
        print(f"    Reasoning: {v['reasoning'][:150]}...")
