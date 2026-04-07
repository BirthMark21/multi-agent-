"""
Lightweight contradiction detector using sentence-transformers cosine similarity.
The critic agent uses the LLM for nuanced detection; this service provides
a fast pre-filter based on semantic distance.
"""
from dataclasses import dataclass


@dataclass
class ContradictionCandidate:
    source_a_url: str
    source_b_url: str
    similarity_score: float  # low similarity between same-topic sources = potential contradiction


class ContradictionDetector:
    def __init__(self, similarity_threshold: float = 0.3):
        self.threshold = similarity_threshold
        self._model = None

    def _get_model(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer
            self._model = SentenceTransformer("all-MiniLM-L6-v2")
        return self._model

    def find_candidates(self, summaries: list[dict]) -> list[ContradictionCandidate]:
        """
        summaries: list of {"url": str, "summary": str}
        Returns pairs with low semantic similarity (potential contradictions).
        """
        if len(summaries) < 2:
            return []

        model = self._get_model()
        texts = [s["summary"] for s in summaries]
        embeddings = model.encode(texts, convert_to_tensor=True)

        from sentence_transformers.util import cos_sim
        candidates = []
        for i in range(len(summaries)):
            for j in range(i + 1, len(summaries)):
                score = float(cos_sim(embeddings[i], embeddings[j]))
                if score < self.threshold:
                    candidates.append(
                        ContradictionCandidate(
                            source_a_url=summaries[i]["url"],
                            source_b_url=summaries[j]["url"],
                            similarity_score=score,
                        )
                    )
        return candidates
