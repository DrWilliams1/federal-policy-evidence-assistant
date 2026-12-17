# AI assistance and review status

This project was developed with ChatGPT coding assistance for implementation, documentation, test design, and initial retrieval judgments. Parallel AI reviewers checked workflow behavior, source handling, and consistency. This is not independent human validation.

The retrieved Federal Register records are live public-source records. Their titles, metadata, links, and extracted passages were fetched programmatically. Synthetic records appear only in explicitly identified unit tests. The initial retrieval questions and relevance judgments are AI-authored and include supporting passages from the fixed real-source corpus.

No paid model API was called by the application or its evaluation. BM25 is a lexical baseline; TF-IDF and LSA fit text representations locally. No supervised relevance classifier or generative answer model is claimed.

The project owner should review the evaluation judgments before making research or résumé claims beyond the measured, provisional results. An independent human judgment pass is the clearest next step toward a stronger benchmark.

