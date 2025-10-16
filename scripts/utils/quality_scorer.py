"""
Quality scoring system for Bentong Ginger RAG Corpus
"""

import re
from typing import Dict, List, Tuple
from dataclasses import dataclass
from .metadata_schema import DocumentMetadata


@dataclass
class QualityCriteria:
    """Quality scoring criteria and weights"""
    
    # Primary criteria (highest weight)
    bentong_specific: bool = False
    malaysian_institution: bool = False
    primary_experimental: bool = False
    gamma_irradiation_focus: bool = False
    
    # Secondary criteria
    mutation_breeding: bool = False
    bioactive_compounds: bool = False
    agronomic_performance: bool = False
    peer_reviewed: bool = False
    
    # Negative criteria
    irrelevant_topic: bool = False
    poor_quality: bool = False
    
    # Language and accessibility
    malay_language: bool = False
    open_access: bool = False


class QualityScorer:
    """Quality scoring system for documents"""
    
    def __init__(self):
        """Initialize the quality scorer with keyword patterns"""
        
        # High-value keywords for Bentong ginger research
        self.bentong_keywords = [
            "bentong", "halia bentong", "zingiber officinale bentong",
            "bentong ginger", "halia bentong"
        ]
        
        self.malaysian_keywords = [
            "malaysia", "mardi", "upm", "ukm", "usm", "um", "utm",
            "universiti putra malaysia", "university of malaya",
            "malaysian", "malaysia"
        ]
        
        self.gamma_irradiation_keywords = [
            "gamma irradiation", "penyinaran gamma", "gamma ray",
            "irradiation", "radiation", "mutagenesis", "mutation breeding"
        ]
        
        self.experimental_keywords = [
            "experiment", "study", "investigation", "analysis",
            "methodology", "results", "findings", "data"
        ]
        
        self.bioactive_keywords = [
            "bioactive", "compounds", "phytochemical", "antioxidant",
            "phenolic", "flavonoid", "essential oil", "volatile"
        ]
        
        self.agronomic_keywords = [
            "agronomic", "yield", "growth", "performance", "cultivation",
            "harvest", "production", "field trial"
        ]
        
        # Negative keywords (reduce score)
        self.irrelevant_keywords = [
            "cancer", "medical", "clinical", "pharmaceutical", "drug",
            "therapy", "treatment", "disease", "pathology"
        ]
    
    def extract_criteria(self, metadata: DocumentMetadata, text: str = "") -> QualityCriteria:
        """
        Extract quality criteria from document metadata and text
        
        Args:
            metadata: DocumentMetadata instance
            text: Full text content (optional)
            
        Returns:
            QualityCriteria instance
        """
        # Combine title, abstract, and text for analysis
        content = f"{metadata.title} {metadata.abstract or ''} {text}".lower()
        
        criteria = QualityCriteria()
        
        # Check for Bentong specificity
        criteria.bentong_specific = any(
            keyword in content for keyword in self.bentong_keywords
        )
        
        # Check for Malaysian institution
        criteria.malaysian_institution = any(
            keyword in content for keyword in self.malaysian_keywords
        ) or metadata.institution in ["MARDI", "UPM", "UKM", "USM", "UM", "UTM"]
        
        # Check for experimental focus
        criteria.primary_experimental = any(
            keyword in content for keyword in self.experimental_keywords
        )
        
        # Check for gamma irradiation focus
        criteria.gamma_irradiation_focus = any(
            keyword in content for keyword in self.gamma_irradiation_keywords
        )
        
        # Check for mutation breeding
        criteria.mutation_breeding = any(
            keyword in content for keyword in ["mutation", "breeding", "mutagenesis", "mutant"]
        )
        
        # Check for bioactive compounds
        criteria.bioactive_compounds = any(
            keyword in content for keyword in self.bioactive_keywords
        )
        
        # Check for agronomic performance
        criteria.agronomic_performance = any(
            keyword in content for keyword in self.agronomic_keywords
        )
        
        # Check for peer review (journal articles)
        criteria.peer_reviewed = metadata.type == "journal"
        
        # Check for Malay language
        criteria.malay_language = metadata.language == "ms"
        
        # Check for open access (if DOI is available)
        criteria.open_access = metadata.doi is not None
        
        # Check for irrelevant content
        criteria.irrelevant_topic = any(
            keyword in content for keyword in self.irrelevant_keywords
        )
        
        return criteria
    
    def calculate_score(self, criteria: QualityCriteria) -> int:
        """
        Calculate quality score based on criteria
        
        Args:
            criteria: QualityCriteria instance
            
        Returns:
            Quality score (-1 to +3)
        """
        score = 0
        
        # Primary scoring criteria
        if criteria.bentong_specific and criteria.malaysian_institution and criteria.primary_experimental:
            score = 3  # Highest score: Malaysian experimental data on Bentong
        elif criteria.bentong_specific and criteria.malaysian_institution:
            score = 2  # Malaysian review/technical report on Bentong
        elif criteria.malaysian_institution and criteria.gamma_irradiation_focus:
            score = 2  # Malaysian gamma irradiation research
        elif criteria.bentong_specific and criteria.primary_experimental:
            score = 2  # Experimental Bentong research (non-Malaysian)
        elif criteria.malaysian_institution and criteria.peer_reviewed:
            score = 1  # Malaysian peer-reviewed research
        elif criteria.gamma_irradiation_focus and criteria.peer_reviewed:
            score = 1  # Non-Malaysian gamma irradiation research
        elif criteria.peer_reviewed:
            score = 0  # General peer-reviewed research
        else:
            score = 0  # Marginally relevant
        
        # Bonus points for additional criteria
        if criteria.bioactive_compounds:
            score += 0.5
        if criteria.agronomic_performance:
            score += 0.5
        if criteria.mutation_breeding:
            score += 0.5
        if criteria.open_access:
            score += 0.5
        
        # Penalty for irrelevant content
        if criteria.irrelevant_topic:
            score = -1
        
        # Ensure score is within bounds
        return max(-1, min(3, int(score)))
    
    def score_document(self, metadata: DocumentMetadata, text: str = "") -> Tuple[int, QualityCriteria]:
        """
        Score a document and return score with criteria
        
        Args:
            metadata: DocumentMetadata instance
            text: Full text content (optional)
            
        Returns:
            Tuple of (score, criteria)
        """
        criteria = self.extract_criteria(metadata, text)
        score = self.calculate_score(criteria)
        return score, criteria
    
    def get_score_explanation(self, score: int, criteria: QualityCriteria) -> str:
        """
        Get human-readable explanation of the score
        
        Args:
            score: Quality score
            criteria: QualityCriteria instance
            
        Returns:
            Explanation string
        """
        explanations = {
            3: "Primary experimental data from Malaysian institution on Bentong ginger",
            2: "Malaysian research on Bentong ginger or gamma irradiation",
            1: "Peer-reviewed research with some relevance",
            0: "Marginally relevant research",
            -1: "Irrelevant or low-quality content"
        }
        
        base_explanation = explanations.get(score, "Unknown score")
        
        # Add specific criteria that contributed
        contributing_factors = []
        if criteria.bentong_specific:
            contributing_factors.append("Bentong-specific")
        if criteria.malaysian_institution:
            contributing_factors.append("Malaysian institution")
        if criteria.gamma_irradiation_focus:
            contributing_factors.append("Gamma irradiation focus")
        if criteria.primary_experimental:
            contributing_factors.append("Experimental data")
        if criteria.bioactive_compounds:
            contributing_factors.append("Bioactive compounds")
        if criteria.agronomic_performance:
            contributing_factors.append("Agronomic performance")
        
        if contributing_factors:
            base_explanation += f" (Factors: {', '.join(contributing_factors)})"
        
        return base_explanation


def create_sample_scoring():
    """Create sample scoring examples"""
    scorer = QualityScorer()
    
    # Sample metadata for testing
    from .metadata_schema import DocumentMetadata
    
    # High-quality Malaysian experimental study
    high_quality = DocumentMetadata(
        id="test_001",
        title="Effects of Gamma Irradiation on Bentong Ginger Bioactive Compounds",
        authors=["Ahmad, M."],
        year=2021,
        journal="Journal of Agricultural Science",
        type="journal",
        institution="MARDI",
        provenance="CrossRef",
        abstract="This study investigated the effects of gamma irradiation on Bentong ginger bioactive compounds..."
    )
    
    # Medium-quality Malaysian review
    medium_quality = DocumentMetadata(
        id="test_002",
        title="Review of Ginger Cultivation in Malaysia",
        authors=["Siti, N."],
        year=2020,
        journal="Malaysian Agricultural Journal",
        type="journal",
        institution="UPM",
        provenance="MyJurnal",
        abstract="This review covers ginger cultivation practices in Malaysia..."
    )
    
    # Low-quality irrelevant study
    low_quality = DocumentMetadata(
        id="test_003",
        title="Cancer Treatment with Ginger Extract",
        authors=["Dr. X"],
        year=2019,
        journal="Medical Journal",
        type="journal",
        institution="Other",
        provenance="PubMed",
        abstract="This study investigated the use of ginger extract in cancer treatment..."
    )
    
    # Test scoring
    for metadata, expected in [(high_quality, 3), (medium_quality, 1), (low_quality, -1)]:
        score, criteria = scorer.score_document(metadata)
        explanation = scorer.get_score_explanation(score, criteria)
        print(f"Document: {metadata.title}")
        print(f"Score: {score} (Expected: {expected})")
        print(f"Explanation: {explanation}")
        print(f"Criteria: Bentong={criteria.bentong_specific}, Malaysian={criteria.malaysian_institution}")
        print("-" * 50)


if __name__ == "__main__":
    create_sample_scoring()
