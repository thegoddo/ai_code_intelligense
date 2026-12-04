"""The same question answering as rag.py, built with LangChain to compare them.

Run with: python -m app.langchain_rag "How does it know a token is too old?"
"""

import sys
from dataclasses import asdict

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.vectorstores import InMemoryVectorStore, VectorStoreRetriever
from langchain_google_genai import ChatGoogleGenerativeAI

from app import llm, rag
from app.chunker import Chunk
from app.config import settings
from app.store import PgStore


class SavedEmbeddings(Embeddings):
    """Reuses the embeddings in our database, so nothing is embedded twice."""

    def __init__(self, vectors: dict[str, list[float]]) -> None:
        self.vectors = vectors

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self.vectors[text] for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return llm.embed_query(text)


def build_retriever(
    saved: list[tuple[Chunk, list[float]]], k: int = rag.TOP_K
) -> VectorStoreRetriever:
    vectors = {rag.format_document(chunk): vector for chunk, vector in saved}
    store = InMemoryVectorStore(SavedEmbeddings(vectors))
    store.add_documents(
        [
            Document(page_content=rag.format_document(chunk), metadata=asdict(chunk))
            for chunk, _ in saved
        ]
    )
    return store.as_retriever(search_kwargs={"k": k})


def to_chunks(documents: list[Document]) -> list[Chunk]:
    return [Chunk(**document.metadata) for document in documents]


def answer(question: str, retriever: VectorStoreRetriever) -> str:
    model = ChatGoogleGenerativeAI(
        model=settings.answer_model, api_key=settings.gemini_api_key, timeout=30, max_retries=2
    )
    chain = (
        {
            "code": retriever | to_chunks | rag.format_code,
            "question": RunnablePassthrough(),
        }
        | ChatPromptTemplate.from_template(rag.PROMPT)
        | model
        | StrOutputParser()
    )
    return chain.invoke(question)


if __name__ == "__main__":
    saved = PgStore(settings.database_url).load("pallets/itsdangerous")
    print(answer(sys.argv[1], build_retriever(saved)))
