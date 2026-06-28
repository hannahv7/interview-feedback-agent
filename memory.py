import os
from dotenv import load_dotenv
from hindsight_client import Hindsight
from pathlib import Path

load_dotenv(dotenv_path=Path(__file__).parent / '.env')

client = Hindsight(
    base_url="https://api.hindsight.vectorize.io",
    api_key=os.getenv("HINDSIGHT_API_KEY")
)

# Store a test memory
client.retain(
    bank_id="session_1",
    content="User struggled with Big-O notation. Confused O(n) with O(n^2)."
)

# Recall it
results = client.recall(bank_id="session_1", query="What did the user fail at?")
print("Recall results:", results)