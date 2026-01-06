"""
Classification Module.

This module implements the final decision logic:
1. Aggregate claim verification results
2. Apply decision rules:
   - If ANY claim is CONTRADICT → prediction = 0
   - Otherwise → prediction = 1
3. Generate human-readable rationale
4. Format output for results.csv
"""

from typing import Dict, Any, List
import logging

logger = logging.getLogger(__name__)


class Classifier:
    """Final classification based on claim verification results."""
    
    def __init__(self):
        """Initialize classifier."""
        logger.info("Initialized Classifier")
    
    def classify(
        self,
        reasoning_result: Dict[str, Any],
        backstory_text: str = ""
    ) -> Dict[str, Any]:
        """
        Classify backstory as consistent (1) or contradictory (0).
        
        Decision Logic:
        - If ANY claim has verdict CONTRADICT → 0
        - Otherwise → 1
        
        Args:
            reasoning_result: Result from ReasoningEngine.process_backstory()
            backstory_text: Original backstory text (for context)
            
        Returns:
            Dictionary with:
            - 'story_id': Backstory ID
            - 'prediction': 0 or 1
            - 'rationale': Human-readable explanation
            - 'details': Detailed breakdown
        """
        backstory_id = reasoning_result['backstory_id']
        verifications = reasoning_result['verifications']
        verdict_counts = reasoning_result['verdict_counts']
        
        logger.info(f"Classifying backstory {backstory_id}")
        
        # Check for contradictions
        contradictions = [
            v for v in verifications
            if v['verdict'] == 'CONTRADICT'
        ]
        
        if contradictions:
            # Any contradiction → prediction = 0
            prediction = 0
            
            # Build rationale highlighting contradictions
            rationale_parts = [
                f"Backstory is INCONSISTENT with the narrative. "
                f"Found {len(contradictions)} contradiction(s):"
            ]
            
            for i, contradiction in enumerate(contradictions[:3], 1):
                rationale_parts.append(
                    f"\n{i}. CLAIM: {contradiction['claim']}\n"
                    f"   CONTRADICTION: {contradiction['reasoning']}"
                )
            
            if len(contradictions) > 3:
                rationale_parts.append(
                    f"\n... and {len(contradictions) - 3} more contradiction(s)."
                )
            
            rationale = "".join(rationale_parts)
            
            logger.info(f"  Prediction: 0 (INCONSISTENT) - {len(contradictions)} contradictions")
        
        else:
            # No contradictions → prediction = 1
            prediction = 1
            
            # Build rationale
            total_claims = len(verifications)
            support_count = verdict_counts['SUPPORT']
            neutral_count = verdict_counts['NEUTRAL']
            
            rationale_parts = [
                f"Backstory is CONSISTENT with the narrative. "
                f"Verified {total_claims} claims: "
                f"{support_count} supported, {neutral_count} neutral, "
                f"0 contradictions."
            ]
            
            # Highlight some supporting evidence
            supports = [v for v in verifications if v['verdict'] == 'SUPPORT']
            
            if supports:
                rationale_parts.append("\n\nKey supporting evidence:")
                for i, support in enumerate(supports[:2], 1):
                    rationale_parts.append(
                        f"\n{i}. CLAIM: {support['claim']}\n"
                        f"   SUPPORT: {support['reasoning']}"
                    )
            
            rationale = "".join(rationale_parts)
            
            logger.info(
                f"  Prediction: 1 (CONSISTENT) - "
                f"{support_count} supports, {neutral_count} neutral"
            )
        
        return {
            'story_id': backstory_id,
            'prediction': prediction,
            'rationale': rationale,
            'details': {
                'total_claims': len(verifications),
                'verdict_counts': verdict_counts,
                'contradictions': len(contradictions)
            }
        }
    
    def classify_batch(
        self,
        reasoning_results: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Classify multiple backstories.
        
        Args:
            reasoning_results: List of reasoning results
            
        Returns:
            List of classification results
        """
        logger.info(f"Classifying {len(reasoning_results)} backstories")
        
        classifications = []
        
        for result in reasoning_results:
            classification = self.classify(result)
            classifications.append(classification)
        
        # Log summary
        predictions = [c['prediction'] for c in classifications]
        consistent_count = sum(1 for p in predictions if p == 1)
        inconsistent_count = sum(1 for p in predictions if p == 0)
        
        logger.info(
            f"Classification complete: "
            f"{consistent_count} consistent, "
            f"{inconsistent_count} inconsistent"
        )
        
        return classifications


def format_results_for_csv(
    classifications: List[Dict[str, Any]],
    include_rationale: bool = True
) -> List[Dict[str, Any]]:
    """
    Format classification results for CSV output.
    
    Args:
        classifications: List of classification results
        include_rationale: Whether to include rationale column
        
    Returns:
        List of dictionaries ready for DataFrame conversion
    """
    logger.info("Formatting results for CSV")
    
    csv_rows = []
    
    for classification in classifications:
        row = {
            'story_id': classification['story_id'],
            'prediction': classification['prediction']
        }
        
        if include_rationale:
            row['rationale'] = classification['rationale']
        
        csv_rows.append(row)
    
    # Sort by story_id
    csv_rows.sort(key=lambda x: x['story_id'])
    
    logger.info(f"Formatted {len(csv_rows)} rows for CSV")
    
    return csv_rows


if __name__ == "__main__":
    # Test classifier
    import sys
    from pathlib import Path
    sys.path.append(str(Path(__file__).parent.parent))
    
    from src.utils import setup_logging
    
    setup_logging(verbose=True)
    
    # Mock reasoning result
    mock_result = {
        'backstory_id': 1,
        'claims': [
            'Jacques Paganel studied geography at age 12',
            'He read Captain Cook\'s journal',
            'He made a telescope'
        ],
        'verifications': [
            {
                'claim': 'Jacques Paganel studied geography at age 12',
                'verdict': 'SUPPORT',
                'reasoning': 'Narrative confirms he studied geography as a child',
                'evidence_count': 3
            },
            {
                'claim': 'He read Captain Cook\'s journal',
                'verdict': 'SUPPORT',
                'reasoning': 'Narrative mentions his love of nautical journals',
                'evidence_count': 2
            },
            {
                'claim': 'He made a telescope',
                'verdict': 'NEUTRAL',
                'reasoning': 'No evidence found about telescope construction',
                'evidence_count': 0
            }
        ],
        'summary': 'Verified 3 claims: 2 SUPPORT, 0 CONTRADICT, 1 NEUTRAL',
        'verdict_counts': {
            'SUPPORT': 2,
            'CONTRADICT': 0,
            'NEUTRAL': 1
        }
    }
    
    classifier = Classifier()
    result = classifier.classify(mock_result)
    
    print(f"\nStory ID: {result['story_id']}")
    print(f"Prediction: {result['prediction']}")
    print(f"\nRationale:\n{result['rationale']}")
    print(f"\nDetails: {result['details']}")
