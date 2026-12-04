from app import langchain_rag, llm
from app.chunker import Chunk


def test_retriever_returns_the_closest_chunk_first(monkeypatch):
    monkeypatch.setattr(llm, "embed_query", lambda question: [1.0, 0.0])
    far = Chunk(file="a.py", name="far", start_line=1, end_line=2, text="x = 1")
    near = Chunk(file="b.py", name="near", start_line=3, end_line=4, text="y = 2")

    retriever = langchain_rag.build_retriever([(far, [0.0, 1.0]), (near, [1.0, 0.1])])

    assert langchain_rag.to_chunks(retriever.invoke("What is y?")) == [near, far]
