
import json
import random
from pathlib import Path

from sklearn.model_selection import train_test_split

SOURCE = Path("data/ecommerce_support.jsonl")
OUTPUT = Path("data/splits")

OUTPUT.mkdir(parents=True, exist_ok=True)

random.seed(42)

# Load dataset
with open(SOURCE, "r", encoding="utf-8") as file:
    data = [
        json.loads(line)
        for line in file
        if line.strip()
    ]

# First split: 80% train, 20% temporary
train_data, temp_data = train_test_split(
    data,
    test_size=0.2,
    random_state=42
)

# Second split: 10% validation, 10% test
validation_data, test_data = train_test_split(
    temp_data,
    test_size=0.5,
    random_state=42
)

def save_jsonl(data, filename):
    with open(OUTPUT / filename, "w", encoding="utf-8") as file:
        for item in data:
            file.write(json.dumps(item, ensure_ascii=False) + "\n")

save_jsonl(train_data, "train.jsonl")
save_jsonl(validation_data, "validation.jsonl")
save_jsonl(test_data, "test.jsonl")

print("Dataset split completed!")
print("Training:", len(train_data))
print("Validation:", len(validation_data))
print("Testing:", len(test_data))
