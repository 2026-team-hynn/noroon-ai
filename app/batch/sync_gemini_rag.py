import argparse
import time
from pathlib import Path

from google import genai

from app.core.config import settings


RAG_DIRECTORY = Path("data/rag/gemini_summary")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Gemini File Search store에 요약 규칙 문서를 업로드합니다."
    )
    parser.add_argument("--store-name", default=settings.GEMINI_FILE_SEARCH_STORE_NAME)
    parser.add_argument(
        "--replace",
        action="store_true",
        help="store의 기존 문서를 삭제한 뒤 현재 규칙 문서로 다시 업로드합니다.",
    )
    return parser.parse_args()


def wait_for_operation(client: genai.Client, operation: object) -> None:
    while not operation.done:
        time.sleep(2)
        operation = client.operations.get(operation)


def main() -> None:
    if not settings.GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY가 설정되어 있지 않습니다.")

    args = parse_args()
    client = genai.Client(api_key=settings.GEMINI_API_KEY)
    store_name = args.store_name

    if not store_name:
        store = client.file_search_stores.create(
            config={
                "display_name": "noroon-region-summary-rules",
                "embedding_model": "models/gemini-embedding-2",
            }
        )
        store_name = store.name
        print(f"created_store_name={store_name}")

    if args.replace:
        for document in client.file_search_stores.documents.list(parent=store_name):
            client.file_search_stores.documents.delete(
                name=document.name,
                config={"force": True},
            )
            print(f"deleted={document.name}")

    for path in sorted(RAG_DIRECTORY.glob("*.md")):
        operation = client.file_search_stores.upload_to_file_search_store(
            file_search_store_name=store_name,
            file=path,
            config={"display_name": path.name},
        )
        wait_for_operation(client, operation)
        print(f"uploaded={path.name}")

    print(f"GEMINI_FILE_SEARCH_STORE_NAME={store_name}")


if __name__ == "__main__":
    main()
