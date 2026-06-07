from services.rag.ingest import ingest_tutorial_directory
from app import app


if __name__ == "__main__":
    with app.app_context():
        result = ingest_tutorial_directory("data/tutorials")
    print(result)

