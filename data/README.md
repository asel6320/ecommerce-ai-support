# Dataset

The study uses a synthetic, English-language E-commerce customer support dataset.
Its Hub repository is **YOUR_HF_USERNAME/ecommerce-customer-support**; use the actual owner shown in the project configuration. No real company/customer data are required.

The 40 underlying scenarios cover 8 categories: Account, Cancellation, Delivery, Other, Payment, Product Issue, Refund and Warranty. Template variations expand these into 1,000 messages. The original scripts in app/services/generate_dataset.py, prepare_final_dataset.py and format_final_dataset.py show how examples were generated, audited, grouped and converted to SFT chat format.

| Split | Examples | Underlying scenarios |
|---|---:|---:|
| Train | 600 | 24 |
| Validation | 200 | 8 |
| Test | 200 | 8 |

Training exemplars contain customer_message, order_id, category, priority, sentiment, recommended_action, tool_required, escalation and ideal_response. The SFT representation uses messages with system, user and assistant roles. The test examples use synthetic order references, distinct from the live PostgreSQL demo orders.

The preserved results are in ../results/. The test data were not used for training. All expected test escalation labels are False, which limits escalation recall evaluation.

To retrieve the original split files (optional; no model weights), set DATASET_ID and HF_TOKEN when needed in .env and run:

    python3 -m pip install huggingface-hub python-dotenv
    python3 scripts/download_dataset.py

The three files are saved under data/huggingface/. They are intentionally not required for inference: the adapter already contains learned parameters and the exact training system prompt is stored in app/services/training_prompt.py.

The runtime demo database is separate from this training dataset; it contains synthetic customer/order records populated by app/database/seed.py and seed_demo.py.
