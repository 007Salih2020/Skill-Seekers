from __future__ import annotations

import json

import faiss
import numpy as np

from app.config import Settings
from app.models.evidence import CombinedEvidence, EvidenceChunk, EvidenceDocument, SearchResult
from app.services.azure_openai_service import AzureOpenAIService
from app.utils.helpers import chunk_text, utc_now_iso


class VectorService:
    def __init__(self, settings: Settings, azure_service: AzureOpenAIService) -> None:
        self.settings = settings
        self.azure_service = azure_service

    def load_combined_evidence(self) -> list[EvidenceDocument]:
        if not self.settings.combined_evidence_path.exists():
            raise FileNotFoundError(
                f"Combined evidence file not found at {self.settings.combined_evidence_path}"
            )
        payload = json.loads(self.settings.combined_evidence_path.read_text(encoding="utf-8"))
        combined = CombinedEvidence.model_validate(payload)
        return combined.documents

    def build_index(self, documents: list[EvidenceDocument] | None = None) -> int:
        active_documents = documents or self.load_combined_evidence()
        chunks: list[EvidenceChunk] = []
        for document in active_documents:
            for index, chunk in enumerate(chunk_text(document.content)):
                chunks.append(
                    EvidenceChunk(
                        chunk_id=f"{document.evidence_id}-{index}",
                        evidence_id=document.evidence_id,
                        source_path=document.source_path,
                        text=chunk,
                        metadata={
                            "title": document.title,
                            "source_type": document.source_type,
                            "extracted_with": document.extracted_with,
                        },
                    )
                )

        if not chunks:
            raise ValueError("No evidence chunks were produced from the combined evidence file.")

        embeddings = np.array(
            self.azure_service.embed_texts([chunk.text for chunk in chunks]),
            dtype=np.float32,
        )
        faiss.normalize_L2(embeddings)

        index = faiss.IndexFlatIP(embeddings.shape[1])
        index.add(embeddings)
        self.settings.vector_db_path.mkdir(parents=True, exist_ok=True)
        faiss.write_index(index, str(self.settings.vector_index_file))

        metadata = {
            "created_at": utc_now_iso(),
            "dimension": int(embeddings.shape[1]),
            "chunks": [chunk.model_dump() for chunk in chunks],
        }
        self.settings.vector_metadata_file.write_text(
            json.dumps(metadata, indent=2),
            encoding="utf-8",
        )
        return len(chunks)

    def search(self, query: str, top_k: int = 5) -> list[SearchResult]:
        if (
            not self.settings.vector_index_file.exists()
            or not self.settings.vector_metadata_file.exists()
        ):
            raise FileNotFoundError(
                "Vector index is missing. Run scripts/build_vector_store.py first."
            )

        index = faiss.read_index(str(self.settings.vector_index_file))
        metadata = json.loads(self.settings.vector_metadata_file.read_text(encoding="utf-8"))
        chunks = [EvidenceChunk.model_validate(chunk) for chunk in metadata["chunks"]]

        query_embedding = np.array(self.azure_service.embed_texts([query]), dtype=np.float32)
        if query_embedding.shape[1] != index.d:
            raise RuntimeError(
                "Vector dimension mismatch. Rebuild the vector store with the current "
                "embedding backend."
            )
        faiss.normalize_L2(query_embedding)

        distances, indices = index.search(query_embedding, min(top_k, len(chunks)))
        results: list[SearchResult] = []
        for score, index_id in zip(distances[0], indices[0], strict=False):
            if index_id < 0:
                continue
            chunk = chunks[int(index_id)]
            results.append(
                SearchResult(
                    chunk_id=chunk.chunk_id,
                    source_path=chunk.source_path,
                    snippet=chunk.text[:500],
                    score=round(float(score), 4),
                    metadata=chunk.metadata,
                )
            )
        return results
