import sys
from pathlib import Path
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import TextLoader, PyPDFLoader
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma

CHUNK_SIZE = 500
CHUNK_OVERLAP = 50
EMBEDDING_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
CHROMA_PERSIST_DIR = "chroma_db"

def load_documents(path: Path):
    docs = []
    for file_path in path.iterdir():
        if file_path.suffix == ".txt":
            from langchain_community.document_loaders import TextLoader
            loader = TextLoader(str(file_path))
        elif file_path.suffix == ".pdf":
            from langchain_community.document_loaders import PyPDFLoader
            loader = PyPDFLoader(str(file_path))
        elif file_path.suffix == ".md":
            from langchain_community.document_loaders import UnstructuredMarkdownLoader
            loader = UnstructuredMarkdownLoader(str(file_path))
        else:
            print(f"Skipping unsupported file: {file_path}")
            continue
        docs.extend(loader.load())
    return docs

def main():
    if len(sys.argv) < 2:
        print("Usage: python index_docs.py <docs_path>")
        sys.exit(1)

    docs_path = Path(sys.argv[1])
    if not docs_path.exists():
        print(f"Path does not exist: {docs_path}")
        sys.exit(1)

    print(f"Loading documents from {docs_path}...")
    documents = load_documents(docs_path)

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP
    )
    split_docs = text_splitter.split_documents(documents)
    print(f"Splitting {len(documents)} documents into chunks...")
    print(f"Total chunks: {len(split_docs)}")

    embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL_NAME)

    if Path(CHROMA_PERSIST_DIR).exists():
        db = Chroma(
            persist_directory=CHROMA_PERSIST_DIR,
            embedding_function=embeddings
        )
    else:
        db = Chroma.from_documents(
            documents=split_docs,
            embedding=embeddings,
            persist_directory=CHROMA_PERSIST_DIR
        )

    print(f"Indexed {len(split_docs)} chunks in Chroma at '{CHROMA_PERSIST_DIR}'")

    query_text = "тест"
    retriever = db.as_retriever()
    results = retriever.get_relevant_documents(query_text)
    print(f"Retrieved {len(results)} documents for query '{query_text}'.")

if __name__ == "__main__":
    main()

