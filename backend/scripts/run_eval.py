"""CLI script to run the evaluation benchmark set and output quantified accuracy metrics."""
import sys
from pathlib import Path

# Add backend directory to sys.path so app modules import properly
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from app.evaluation.evaluator import evaluator

def main():
    evaluator.run_benchmark()

if __name__ == "__main__":
    main()
