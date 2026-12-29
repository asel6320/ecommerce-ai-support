# AI Customer Support Manager — E-commerce Capstone

**Fine-tuned Qwen2.5-1.5B-Instruct (QLoRA) · PostgreSQL · FastAPI · Telegram**

This academic prototype classifies customer tickets, determines priority and sentiment, looks up verified order information, applies business rules, and drafts customer replies or records human escalation. The model was fine-tuned in Google Colab and its adapter was saved to Hugging Face. No paid LLM API, hosted inference endpoint or Docker Hub account is necessary.

## Model and dataset

- Base: [Qwen/Qwen2.5-1.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct)
- Trained adapter: **YOUR_HF_USERNAME/qwen-ecommerce-support-qlora**
- SFT dataset: **YOUR_HF_USERNAME/ecommerce-customer-support**

Replace YOUR_HF_USERNAME with the student's actual Hugging Face owner in these values (or enter the real adapter ID when prompted). The model and dataset were previously uploaded by the student. The submission does not embed weights or credentials. For private repositories the instructor must have authorized access and use their own read token; a student's personal token must not be shared. A public model repository needs no token. The author decides repository visibility after checking that the files contain only permitted synthetic data.

See [dataset documentation](data/README.md) and [evaluation report](results/capstone_evaluation.md).

## 1. Instructor: run with Docker (no training)

Requirements: Docker Engine with Docker Compose v2 (or Docker Desktop for Mac/Windows), Internet for the initial dependency and weight downloads, and Python 3 for the optional secret-generation script. A CPU-only container is supplied. Budget roughly 12 GB of available RAM for the Docker VM/processes (a host with 16 GB or more is recommended), 10–15 GB of free disk, and a few CPU cores. The 1.5B base model is loaded in float32 on CPU, so inference can be substantially slower than the measured Colab GPU experiment. Actual resource use depends on hardware. Use Colab below if the teacher's computer cannot run the model.

**A. Download the repository**

    git clone https://github.com/YOUR_GITHUB_USERNAME/ecommerce-ai-support.git
    cd ecommerce-ai-support

Use the student's actual GitHub URL, or use Code → Download ZIP and extract it. Private GitHub repositories require separate instructor access.

**B. Create local environment variables**

    python3 scripts/setup_env.py

Enter the actual trained adapter ID. Enter a personal read-only HF token only if access requires it. Press Enter to skip Telegram if just testing FastAPI. The script generates PostgreSQL and internal API secrets in a local .env file and never prints them.

Alternatively copy .env.example to .env, set the actual repository names, and fill the four secret fields with fresh random values. Use a URL-safe hexadecimal POSTGRES_PASSWORD. Never publish .env. If changing a persisted PostgreSQL password, update the existing role explicitly; generating new secrets over an existing database volume is not a migration.

**C. Build and start**

    docker compose up --build -d
    docker compose logs -f api

The first run installs CPU PyTorch and dependencies, starts PostgreSQL, seeds 10 synthetic customers with 40 original orders plus a demo account with 7 additional orders, downloads the saved adapter and base model into the persistent Hugging Face cache volume, then starts FastAPI. Wait for the message that Qwen is loaded. Ctrl+C stops log viewing, not the containers.

    docker compose ps

Wait until API is healthy. Docker downloads model weights to the machine running Docker; it does not use Google's GPU. No weights are stored in GitHub. Ports are bound to loopback and PostgreSQL is not exposed to the host.

**D. Test the actual model**

Open [http://localhost:8080/docs](http://localhost:8080/docs). If you changed API_PORT in .env, use that port.

POST /support/analyze — provide the X-API-Key from your local .env and the following JSON:

    {
      "customer_message": "Order 10005 says delivered, but I never received it.",
      "order_id": "10005",
      "telegram_user_id": 900000005
    }

This is a seeded synthetic identity, not a Telegram login. Expected: order recorded as Delivered, conflict with customer complaint, human escalation, and a customer-facing answer grounded in the database. The API also returns internal analysis for the operator.

For a convenient command-line demo, use:

    docker compose exec api python scripts/demo_requests.py

Run all seven illustrative scenarios (takes longer on CPU):

    docker compose exec api python scripts/demo_requests.py --all

The script checks the actual model output; it does not print the API key. The examples use the original seed identities instead of the separately enrolled live Telegram demo user. The operator queue can contain these simulated cases, but they cannot be sent to real Telegram accounts.

Optional backend integration test (fake LLM, isolated disposable SQLite database, no Telegram calls):

    docker compose exec api python -m tests.test_demo_backend

This tests the pipeline, not model accuracy. To recompute saved evaluation metrics without Docker or dependencies:

    python3 scripts/evaluate_saved.py

**E. Stop**

    docker compose --profile telegram down

This stops containers while preserving PostgreSQL and Hugging Face volumes. Do not remove volumes if you need to retain demo tickets. No connection to the student's old local PostgreSQL database is used.

## 2. Optional: Telegram front end with Docker

Create a dedicated personal test bot via @BotFather. Put its token in local .env (TELEGRAM_BOT_TOKEN). Never submit it to GitHub. If using the same token in Colab, stop that bot process first so two pollers do not compete.

    docker compose --profile telegram up -d --build
    docker compose logs -f telegram

After the API is healthy, the bot will poll Telegram. Send:

1. /start followed by DEMO_ENROLL_CODE from local .env (private chat).
2. /orders to see your synthetic orders.
3. Any customer question.

| Message | Expected business case |
|---|---|
| Where is my order 20001? It hasn't arrived. | Delayed delivery, In Transit |
| Order 20002 says delivered, but I never received it. | Delivered dispute, create operator ticket |
| I want to cancel order 20003. | Processing, cancellation eligibility review |
| Where is my refund for order 20004? | Cancelled, recorded refund Completed |
| Please cancel order 20005. | Shipped, refer to operator |
| I was charged twice for order 20006. | Payment dispute, escalation |
| Where is my order? | Ask for order number, then send 20007 |
| Where is order 10001? | Deny access to another customer's order |

To act as the operator, send /staff followed by DEMO_OPERATOR_CODE, then /queue. Select an actual escalated ticket ID and send /reply TICKET_ID Your human response. The reply is delivered to the enrolled customer and recorded in PostgreSQL. For a single-account demo, operator commands are explicit; ordinary customer messages never show classification labels. A separate operator account receives escalation notifications. The model can itself recommend additional escalations.

Do not publish screenshots with enrollment codes or secrets. This is a local academic demo, not a public production endpoint. Human review does not execute real refunds or cancellations; it checks eligibility and records escalation. The shop data are synthetic.

## 3. Alternative: Google Colab (GPU, no Docker)

If local Docker is too slow, use [notebooks/ecommerce_demo_colab.ipynb](notebooks/ecommerce_demo_colab.ipynb). Open the notebook in Google Colab, select a GPU runtime (subject to availability), and upload the GitHub Download ZIP when prompted. Set the actual trained adapter repo ID; use your own authorized Hugging Face read token if needed. A Telegram bot token is optional: without one, the notebook runs two real FastAPI demo requests. With a token, it runs the bot for interactive demonstration.

The corrected Colab workflow loads the adapter once and uses the FastAPI ASGI TestClient inside the same process, avoiding the unreliable localhost server connection that occurred in the earlier Colab prototype. It still runs the real Qwen and PostgreSQL. Unlike the Docker run, this is an in-process demonstration rather than a publicly reachable HTTP service. It creates a temporary synthetic PostgreSQL copy within Colab and never modifies the student's Mac database. Stop the runtime when finished.

## 4. Design

    Customer -> Telegram Bot -> authenticated FastAPI
             -> Fine-tuned Qwen (classification and tool decision)
             -> authorized PostgreSQL order lookup when needed
             -> business rules and escalation checks
             -> Fine-tuned Qwen (second request, selects verified response)
             -> support ticket / message / tool log -> customer or operator

Hugging Face stores the adapter and training data. The inference process retrieves model weights from the Hub once (then uses the local cache); the training dataset is not queried at runtime. PostgreSQL stores current orders, customers, support tickets, messages and tool logs. The model's initial response draft is internal; the final reply is constrained to verified response candidates or a safe fallback to avoid ungrounded facts. This is not unconstrained free-form LLM generation. Access to orders is checked against the customer identity.

## 5. Evaluation

Dataset: 1,000 synthetic examples, 600 train / 200 validation / 200 test, grouped by underlying scenarios. The model was adapted with QLoRA in Google Colab. See [raw data and audit](results/) and [reproducible saved-output evaluation script](scripts/evaluate_saved.py). Exact hyperparameters and training logs should be supplied in the student's original training notebook, not inferred from examples.

| Metric | Base | Fine-tuned |
|---|---:|---:|
| Category accuracy (JSON extracted) | 81.5% | **99.0%** |
| Priority accuracy | 58.0% | **64.5%** |
| Sentiment accuracy | **92.5%** | 87.5% |
| Strict JSON schema validity | 0.0% | **100.0%** |
| Tool selection accuracy | 0.0% | **98.5%** |
| Escalation accuracy | 44.0% | **88.0%** |
| Recommended action exact match | 0.0% | **25.5%** |
| Response quality (AI rubric, 40 paired examples) | 38.75% | **61.25%** |
| Unsupported-claim proxy (AI review, 40 paired examples) | 50.0% | **25.0%** |
| Mean latency on saved evaluation | **5.23 s** | 6.28 s |

The original strict evaluation gave the base model 0% on all fields because it wrapped JSON in Markdown. The field-level comparison above extracts JSON before comparing. The test set has no positive escalation cases; escalation recall is undefined. The sample includes only eight underlying test scenarios, and the response-quality/unsupported-claim audit is one AI review, not independent human annotation. These results are not end-to-end production performance or Docker latency.

## 6. Business impact (illustrative, not measured)

For a store with 500 tickets/day, if 30% can genuinely be completed without staff and each saves four minutes, this would save 600 operator-minutes (10 hours) per day. At an assumed $15/hour, the gross capacity value is $150/day, before infrastructure and quality review costs. This is a projected scenario, not a demonstrated savings claim; measure it on real end-to-end tickets before making business commitments.

## 7. Repository contents and reproducibility

- app/ — database models and seed data, APIs, Qwen inference, order tools, business rules, Telegram integration.
- Dockerfile, compose.yaml, .env.example — isolated reproducible run configuration.
- tests/ — deterministic backend checks with a fake classifier.
- notebooks/ — corrected Colab inference notebook; include original training/evaluation notebooks from the student separately after removing secrets and clearing outputs.
- data/README.md — training dataset description and Hugging Face reference.
- results/ — 200 saved paired predictions, audited quality labels, report and recalculated comparison.
- scripts/ — setup, real API demonstration, dataset download, and saved-results evaluation.

The earlier student-confirmed Colab Telegram prototype used in-process FastAPI. The Docker package adds true HTTP networking and CPU inference. Docker/YAML/Python static validation was performed, but the final image build and live Docker inference still need to be executed on a machine with Docker, sufficient memory and Hub repository access. This package is not a 24/7 deployment.

Official setup references: [Docker Compose startup order](https://docs.docker.com/compose/how-tos/startup-order/), [Docker Desktop licensing](https://docs.docker.com/subscription-billing/desktop-license/), [PyTorch CPU installation](https://docs.pytorch.org/get-started/previous-versions/), [Hugging Face repository access](https://huggingface.co/docs/hub/repositories-settings), and [GitHub first push](https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github).
