"""CLI script to run data ingestion and populate database vector store."""
import sys
from pathlib import Path

# Add backend directory to sys.path so app modules import properly
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from app.services.ingestion import ingestion_service

def main():
    print("Starting OSU Degree Advisor ingestion pipeline...")
    count = ingestion_service.ingest_all()
    print(f"Ingestion finished! Total indexed chunks: {count}")

if __name__ == "__main__":
    main()
