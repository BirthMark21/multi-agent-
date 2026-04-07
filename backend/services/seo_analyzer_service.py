import re
from typing import Dict, List
import textstat
import yake

import structlog

logger = structlog.get_logger()


class SEOAnalyzerService:
    """Analyze content for SEO optimization."""
    
    def __init__(self):
        self.kw_extractor = yake.KeywordExtractor(
            lan="en",
            n=3,  # max ngram size
            dedupLim=0.9,
            top=20,
            features=None
        )
    
    def analyze(self, content: str, title: str = "") -> Dict:
        """Perform comprehensive SEO analysis."""
        return {
            "keywords": self.extract_keywords(content),
            "readability_score": self.calculate_readability(content),
            "word_count": self.count_words(content),
            "meta_description": self.generate_meta_description(content, title),
            "internal_links": self.extract_links(content, internal=True),
            "external_links": self.extract_links(content, internal=False),
            "heading_structure": self.analyze_headings(content),
            "keyword_density": self.calculate_keyword_density(content),
        }
    
    def extract_keywords(self, content: str) -> List[Dict]:
        """Extract top keywords using YAKE algorithm."""
        try:
            keywords = self.kw_extractor.extract_keywords(content)
            return [
                {"keyword": kw, "score": round(score, 4)}
                for kw, score in keywords
            ]
        except Exception as e:
            logger.error("keyword_extraction_failed", error=str(e))
            return []
    
    def calculate_readability(self, content: str) -> Dict:
        """Calculate multiple readability scores."""
        try:
            return {
                "flesch_reading_ease": round(textstat.flesch_reading_ease(content), 2),
                "flesch_kincaid_grade": round(textstat.flesch_kincaid_grade(content), 2),
                "gunning_fog": round(textstat.gunning_fog(content), 2),
                "automated_readability_index": round(textstat.automated_readability_index(content), 2),
                "coleman_liau_index": round(textstat.coleman_liau_index(content), 2),
            }
        except Exception as e:
            logger.error("readability_calculation_failed", error=str(e))
            return {}
    
    def count_words(self, content: str) -> int:
        """Count words in content."""
        return len(re.findall(r'\w+', content))
    
    def generate_meta_description(self, content: str, title: str = "") -> str:
        """Generate SEO-optimized meta description (155-160 chars)."""
        # Extract first meaningful paragraph
        paragraphs = [p.strip() for p in content.split('\n\n') if len(p.strip()) > 50]
        if not paragraphs:
            return title[:160] if title else ""
        
        first_para = paragraphs[0]
        # Remove markdown formatting
        first_para = re.sub(r'[#*_\[\]()]', '', first_para)
        
        # Truncate to 155 chars
        if len(first_para) > 155:
            return first_para[:152] + "..."
        return first_para
    
    def extract_links(self, content: str, internal: bool = True) -> List[str]:
        """Extract internal or external links from markdown content."""
        # Match markdown links [text](url)
        links = re.findall(r'\[([^\]]+)\]\(([^\)]+)\)', content)
        
        if internal:
            # Internal links typically start with / or #
            return [url for text, url in links if url.startswith(('/','#'))]
        else:
            # External links start with http
            return [url for text, url in links if url.startswith('http')]
    
    def analyze_headings(self, content: str) -> Dict:
        """Analyze heading structure (H1, H2, H3, etc.)."""
        headings = {
            "h1": len(re.findall(r'^# ', content, re.MULTILINE)),
            "h2": len(re.findall(r'^## ', content, re.MULTILINE)),
            "h3": len(re.findall(r'^### ', content, re.MULTILINE)),
            "h4": len(re.findall(r'^#### ', content, re.MULTILINE)),
        }
        return headings
    
    def calculate_keyword_density(self, content: str) -> Dict:
        """Calculate density of top keywords."""
        words = re.findall(r'\w+', content.lower())
        total_words = len(words)
        
        if total_words == 0:
            return {}
        
        # Count word frequency
        word_freq = {}
        for word in words:
            if len(word) > 3:  # Ignore short words
                word_freq[word] = word_freq.get(word, 0) + 1
        
        # Calculate density for top 10 words
        top_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)[:10]
        return {
            word: round((count / total_words) * 100, 2)
            for word, count in top_words
        }
