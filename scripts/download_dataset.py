"""Download the existing Hugging Face SFT splits (no model weights)."""
import argparse
import os
from pathlib import Path
import shutil
from dotenv import load_dotenv
from huggingface_hub import hf_hub_download

load_dotenv()
parser = argparse.ArgumentParser()
parser.add_argument("--dataset-id", default=os.environ.get("DATASET_ID"))
args = parser.parse_args()
if not args.dataset_id or args.dataset_id.startswith("YOUR_"):
    parser.error("Set DATASET_ID in .env or pass --dataset-id owner/ecommerce-customer-support")
target = Path("data/huggingface")
target.mkdir(parents=True, exist_ok=True)
for name in ("train.jsonl", "validation.jsonl", "test.jsonl"):
    path = hf_hub_download(repo_id=args.dataset_id, filename=name, repo_type="dataset",
                           token=os.environ.get("HF_TOKEN") or None)
    shutil.copyfile(path, target / name)
    print(name, "downloaded")
