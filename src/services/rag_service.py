
"""Food Guardian ChromaDB RAG with automatic index initialization."""

import json
import logging
from pathlib import Path
from threading import Lock

from src.config import (
    BASE_DIR,
    CHROMA_PATH,
    RAG_EMBEDDING_MODEL,
)

logger = logging.getLogger(__name__)

# Avoid concurrent index initialization within one process.
_INDEX_LOCK = Lock()


class FoodRAGService:

    COLLECTION = 'food_guardian_docs_v3'

    def __init__(self, path=None, embedder=None, client=None):

        self.path = Path(path or CHROMA_PATH)

        if client is None:
            import chromadb

            client = chromadb.PersistentClient(
                path=str(self.path)
            )

        self.client = client

        self.collection = client.get_or_create_collection(
            name=self.COLLECTION
        )

        if embedder is None:
            from sentence_transformers import SentenceTransformer

            embedder = SentenceTransformer(
                RAG_EMBEDDING_MODEL
            )

        self.embedder = embedder

    # ==================================================
    # Embedding
    # ==================================================

    def _embed(self, texts):

        # E5 models expect query:/passage: prefixes.

        return self.embedder.encode(
            texts,
            normalize_embeddings=True
        ).tolist()

    # ==================================================
    # Document indexing
    # ==================================================

    def index_documents(self, documents):

        ids = []
        texts = []
        metadata = []

        for d in documents:

            content = str(
                d.get('content', '')
            ).strip()

            if not content or not str(d.get('id', '')).strip():
                continue

            if len(content) > 1800:

                chunks = [
                    content[i:i + 1200]
                    for i in range(0, len(content), 1200)
                ]

            else:
                chunks = [content]

            for i, chunk in enumerate(chunks):

                ids.append(f"{d['id']}_{i}")

                texts.append(chunk)

                metadata.append({
                    'title': str(
                        d.get('title', '未命名')
                    ),
                    'source_url': str(
                        d.get('source_url', '')
                    ),
                    'source_label': str(
                        d.get('source_label', '專案示範資料')
                    ),
                    'verified': bool(
                        d.get('verified', False)
                    )
                })

        if not texts:
            return 0

        vectors = self._embed([
            'passage: ' + text
            for text in texts
        ])

        self.collection.upsert(
            ids=ids,
            embeddings=vectors,
            documents=texts,
            metadatas=metadata
        )

        return len(texts)

    # ==================================================
    # Automatic index initialization
    # ==================================================

    def ensure_index(self):

        existing_count = self.collection.count()

        if existing_count > 0:
            return existing_count

        with _INDEX_LOCK:

            # Check again after acquiring the lock.
            existing_count = self.collection.count()

            if existing_count > 0:
                return existing_count

            folder = (
                BASE_DIR
                / 'data'
                / 'knowledge_base'
                / 'rag_documents'
            )

            files = sorted(
                folder.glob('official_*.json')
            )

            documents = []

            for file in files:

                obj = json.loads(
                    file.read_text(encoding='utf-8')
                )

                entries = (
                    obj if isinstance(obj, list)
                    else [obj]
                )

                for d in entries:

                    if not (
                        d.get('verified') is True
                        and str(
                            d.get('source_url', '')
                        ).startswith('https://')
                    ):

                        raise ValueError(
                            f'文件缺少來源或未核對：'
                            f'{d.get("id", file.name)}'
                        )

                    documents.append(d)

            if not documents:

                raise ValueError(
                    '找不到 official_*.json 文件'
                )

            count = self.index_documents(documents)

            if count == 0:

                raise ValueError(
                    '未能建立任何文件索引'
                )

            logger.info(
                'Auto-indexed %s verified passages from %s files.',
                count,
                len(files)
            )

            return count

    # ==================================================
    # Semantic retrieval
    # ==================================================

    def search(self, query, top_k=3):

        # Automatically build the index if it is empty.
        if self.collection.count() == 0:

            try:

                self.ensure_index()

            except Exception:

                logger.exception(
                    'Automatic RAG index initialization failed.'
                )

                return {
                    'status': 'not_ready',
                    'message': 'ChromaDB 自動建立索引失敗，請檢查部署紀錄。',
                    'results': []
                }

        count = min(
            top_k,
            self.collection.count()
        )

        if count <= 0:
            return {
                'status': 'not_ready',
                'message': 'ChromaDB 尚無可檢索文件。',
                'results': []
            }

        hits = self.collection.query(
            query_embeddings=self._embed([
                'query: ' + query
            ]),
            n_results=count,
            include=[
                'documents',
                'metadatas',
                'distances'
            ]
        )

        results = []

        for text, meta, distance in zip(
            hits['documents'][0],
            hits['metadatas'][0],
            hits['distances'][0]
        ):

            results.append({
                'text': text,
                'title': meta.get('title', ''),
                'source_url': meta.get('source_url', ''),
                'source_label': meta.get('source_label', ''),
                'verified': bool(
                    meta.get('verified', False)
                ),
                'distance': round(float(distance), 4)
            })

        if all(r['verified'] for r in results):

            warning = (
                '檢索結果有來源網址，但內容為人工整理摘要，'
                '不代表機關審核或個別食材安全保證；'
                '請核對原始來源及適用條件。'
            )

        else:

            warning = (
                '檢索含未核對示範資料，'
                '請勿當作官方安全建議。'
            )

        return {
            'status': 'ok',
            'results': results,
            'warning': warning
        }
