from fastapi import APIRouter, HTTPException, Depends, Query
from langchain_community.document_loaders import TextLoader, PyPDFLoader, UnstructuredMarkdownLoader
from server.vector_store import get_vector_store
from server.auth import get_current_user, oauth2_scheme
import os

router = APIRouter()

LOADING_EXTENSIONS = {
    ".txt": TextLoader,
    ".pdf": PyPDFLoader,
    ".md": UnstructuredMarkdownLoader,
}


def load_document(file_path: str):
    ext = os.path.splitext(file_path)[1].lower()
    loader_class = LOADING_EXTENSIONS.get(ext)
    if not loader_class:
        raise ValueError(f"Формат файла {ext} не поддерживается")
    return loader_class(file_path).load()


# Check JWT and admin
def admin_auth(token: str = Depends(oauth2_scheme)):
    user = get_current_user(token)
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Нет прав для индексирования документов")
    return True


@router.post("/admin/index")
def index_docs_endpoint(
    folder_path: str = Query(..., description="Путь к папке с документами"),
    _: bool = Depends(admin_auth),
):
    if not os.path.exists(folder_path):
        raise HTTPException(status_code=404, detail=f"Папка {folder_path} не найдена")
    
    store = get_vector_store()
    total_docs = 0
    errors = []

    for fname in os.listdir(folder_path):
        fpath = os.path.join(folder_path, fname)
        try:
            docs = load_document(fpath)
            store.add_documents(docs)
            total_docs += len(docs)
        except Exception as e:
            errors.append(f"{fname}: {e}")

    return {
        "status": "ok",
        "indexed_documents": total_docs,
        "errors": errors,
    }
