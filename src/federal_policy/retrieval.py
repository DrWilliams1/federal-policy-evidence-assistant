"""Three explicit retrieval baselines. No answer labels or paid model calls."""
from __future__ import annotations

from collections import Counter
import math

from .text import STOPWORDS, retrieval_text, tokenize


class Retriever:
    """BM25, TF-IDF cosine, and latent semantic analysis on the same collection.

    All methods require lexical overlap. A score is a ranking signal, not a
    probability that a document answers the question. LSA is an unsupervised
    low-rank text model, not a pretrained language model.
    """

    def __init__(self, documents: list[dict], method: str = "bm25"):
        if method not in {"bm25", "tfidf", "lsa"}:
            raise ValueError("method must be bm25, tfidf, or lsa")
        if len({str(d["document_number"]) for d in documents}) != len(documents):
            raise ValueError("Duplicate document numbers are not accepted")
        self.documents = documents
        self.method = method
        self.k1, self.b = 1.5, 0.75
        self.texts = [retrieval_text(doc) for doc in documents]
        self.terms = [Counter(tokenize(text)) for text in self.texts]
        self.lengths = [sum(terms.values()) for terms in self.terms]
        self.avgdl = sum(self.lengths) / len(documents) if documents else 1.0
        self.avgdl = max(self.avgdl, 1.0)
        frequency = Counter(term for terms in self.terms for term in terms)
        n = len(documents)
        self.idf = {term: math.log(1 + (n-count+0.5)/(count+0.5)) for term, count in frequency.items()}
        self.vectorizer = self.matrix = self.svd = self.latent = None
        if method != "bm25" and documents and frequency:
            from sklearn.feature_extraction.text import TfidfVectorizer
            self.vectorizer = TfidfVectorizer(tokenizer=tokenize, token_pattern=None,
                                            lowercase=False, sublinear_tf=True)
            self.matrix = self.vectorizer.fit_transform(self.texts)
            if method == "lsa" and min(self.matrix.shape) > 2:
                from sklearn.decomposition import TruncatedSVD
                from sklearn.preprocessing import normalize
                components = min(64, self.matrix.shape[0]-1, self.matrix.shape[1]-1)
                self.svd = TruncatedSVD(n_components=components, n_iter=7, random_state=42)
                self.latent = normalize(self.svd.fit_transform(self.matrix))

    def export_index(self) -> dict:
        """Exact same BM25 model for Python and the standalone dashboard."""
        return {"method": "bm25", "version": "bm25-v1", "k1": self.k1, "b": self.b,
                "stopwords": sorted(STOPWORDS), "idf": self.idf, "avgdl": self.avgdl,
                "documents": [{"document_number": doc["document_number"], "length": length,
                               "terms": dict(terms)} for doc, length, terms in
                              zip(self.documents, self.lengths, self.terms)]}

    def _scores(self, query: str) -> list[float]:
        words = set(tokenize(query))
        if not words or not self.documents:
            return [0.0] * len(self.documents)
        if self.method == "bm25":
            scores = []
            for length, terms in zip(self.lengths, self.terms):
                norm = self.k1 * (1-self.b+self.b*length/self.avgdl)
                scores.append(sum(self.idf.get(word, 0.0)*terms[word]*(self.k1+1)/(terms[word]+norm)
                                  for word in words if terms[word]))
            return scores
        if self.vectorizer is None:
            return [0.0] * len(self.documents)
        vector = self.vectorizer.transform([query])
        if not vector.nnz:
            return [0.0] * len(self.documents)
        if self.method == "lsa" and self.svd is not None:
            from sklearn.preprocessing import normalize
            scores = (self.latent @ normalize(self.svd.transform(vector)).T).ravel().tolist()
        else:
            scores = (self.matrix @ vector.T).toarray().ravel().tolist()
        return [max(float(score), 0.0) if words.intersection(terms) else 0.0
                for score, terms in zip(scores, self.terms)]

    def evidence(self, document: dict, query: str) -> dict | None:
        words = set(tokenize(query))
        passages = list(document.get("passages", []))
        abstract = document.get("abstract") or ""
        if abstract and not any(p.get("text") == abstract for p in passages):
            passages.append({"passage_id": document["document_number"] + ":abstract", "text": abstract})
        if not passages:
            return None
        def score(passage):
            overlap = words.intersection(tokenize(passage.get("text", "")))
            return sum(self.idf.get(word, 0.0) for word in overlap)
        best = max(passages, key=score)
        if score(best) <= 0:
            return None
        return {"passage_id": best["passage_id"], "text": best["text"],
                "matching_terms": sorted(words.intersection(tokenize(best["text"]))),
                "source_kind": "metadata_abstract" if best["passage_id"].endswith(":abstract") else document.get("content_source", "unknown")}

    def search(self, query: str, limit: int = 5) -> list[dict]:
        if not isinstance(query, str) or len(query) > 2000:
            raise ValueError("Query must be a string no longer than 2,000 characters")
        if not 1 <= limit <= 100:
            raise ValueError("limit must be 1..100")
        scores = self._scores(query)
        order = sorted((i for i, score in enumerate(scores) if score > 1e-12),
                       key=lambda i: (-scores[i], self.documents[i]["document_number"]))[:limit]
        output = []
        for i in order:
            doc = self.documents[i]
            output.append({"document_number": doc["document_number"], "title": doc["title"],
                           "score": scores[i], "method": self.method,
                           "publication_date": doc.get("publication_date"), "type": doc.get("type"),
                           "html_url": doc.get("html_url"), "pdf_url": doc.get("pdf_url"),
                           "topics": doc.get("topics", []), "evidence": self.evidence(doc, query),
                           "interpretation": "Retrieved source material; relevance and legal applicability require review"})
        return output

