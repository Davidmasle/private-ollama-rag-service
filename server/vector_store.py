from langchain_community.embeddings.huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma

DB_DIR = "./db"
LOCAL_MODEL_NAME = "./models/all-MiniLM-L6-v2"  # путь к локальной модели

def get_vector_store():
    embeddings = HuggingFaceEmbeddings(model_name=LOCAL_MODEL_NAME)
    return Chroma(persist_directory=DB_DIR, embedding_function=embeddings)

def add_document(store, text: str, doc_id: str):
    store.add_texts([text], metadatas=[{"id": doc_id}])
    store.persist()

def query(store, query_text: str, top_k=3):
    return store.similarity_search(query_text, k=top_k)
