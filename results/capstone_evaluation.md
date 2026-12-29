# E-commerce AI Customer Support Manager — Evaluation

## Experiment design

Base: Qwen2.5-1.5B-Instruct. Fine-tuned: QLoRA adapter for e-commerce support (as reported in the project). Both supplied CSVs contain the same 200 test messages, in the same order, with identical reference labels. All expected escalation labels are False. This report evaluates saved outputs; no additional training or inference was performed.

## 1. Automated evaluation (200 matched examples)

| Metric | Base | Fine-tuned |
|---|---:|---:|
| Strict JSON schema validity | 0.0% | 100.0% |
| Category accuracy, after JSON extraction | 81.5% | 99.0% |
| Priority accuracy, after JSON extraction | 58.0% | 64.5% |
| Sentiment accuracy, after JSON extraction | 92.5% | 87.5% |
| Recommended action accuracy, after JSON extraction | 0.0% | 25.5% |
| Tool required accuracy, after JSON extraction | 0.0% | 98.5% |
| Escalation accuracy, after JSON extraction | 44.0% | 88.0% |
| Mean latency (s) | 5.229 | 6.283 |

Every base response was wrapped in a Markdown code fence, so the existing strict evaluator marked all fields incorrect. Extracting the JSON from both sets reveals the true field-level exact-match results above. Base tool_required is null in 199 cases and a string in one, so it still never matches the expected Boolean. Recommended action is exact match, not semantic equivalence. Strict all-fields-correct was 0/200 on base and 25/200 on fine-tuned. Fine-tuned escalation produced 24 false positives, base 112 after JSON extraction. Recall on actual escalation cases is undefined: the test contains no positive examples. Category/priority figures are limited by the eight underlying synthetic scenarios.

## 2. Response quality and hallucination audit (40 paired messages)

Deterministic stratified sample: five examples per category, Python random.Random(42), categories sorted, sample indices sorted within each category. There are 40 customer messages and 80 saved responses. A single AI reviewer (ChatGPT) assigned rubric scores after reading the original customer message, reference and generated response. It is not independent human evaluation.

Quality rubric: 2 = appropriate specific next step or answer consistent with the supplied context; 1 = relevant but vague, incomplete, redundant or promises unsupported follow-up; 0 = materially misleading, wrong interpretation or an unsupported answer to the main question. Some cases only require a pre-tool response, not a verified final answer. Normalized quality = sum of scores / (2 × number of responses).

Unsupported-claim proxy for hallucination: mark a response if it introduces an unverified concrete company policy or service, contact/site, order/refund status, ongoing action, specific timeline, or materially misstates the customer facts. Vague future offers to help are not factual claims; unsupported promises can still lower quality. A generic placeholder alone is a usability issue. Because the database state and company policy are not in these CSVs, unsupported claims are risks, not proven real-world falsehoods.

| Metric | Base | Fine-tuned |
|---|---:|---:|
| Normalized response quality | 31/80 (38.8%) | 49/80 (61.3%) |
| Fully adequate response (score 2) | 5/40 (12.5%) | 19/40 (47.5%) |
| Unsupported-claim rate | 20/40 (50.0%) | 10/40 (25.0%) |

Audit evidence: response_quality_audit.csv contains the actual responses and reviewer rationales. Examples: the base model claimed specific supported payment methods and a three-business-day refund processing timeline without evidence; the fine-tuned model generally offered to check first. However, the fine-tuned model misread “ordered the wrong item” as “received the wrong item” and assumed that gift wrapping exists. Its password-reset answers were too generic, while some base answers were more actionable.

## 3. Business interpretation

The adapter substantially improves machine-readable routing and tool selection, with higher category and priority exact-match accuracy after extracting the baseline JSON. Sentiment accuracy decreases, latency increases, and recommended-action exact match remains weak. The model should assist support operators, while order status and action eligibility are validated against PostgreSQL. Never claim a refund/cancellation is completed without the corresponding database/action confirmation.

Illustrative business case (not measured): 500 tickets/day × 30% genuinely automated × 4 operator minutes saved = 600 minutes/day (10 operator-hours/day). At an assumed $15/hour, estimated gross capacity value is $150/day before costs, escalations, and review overhead. This is a scenario, not demonstrated savings. The real automation rate requires live end-to-end tests.

## 4. Limitations and remaining prototype verification

- No positive escalation cases in the 200-row test; add a small separate challenge set if demonstrating escalation recall. Do not use that set to train the model.
- Synthetic paraphrases share eight underlying test scenarios; do not interpret 200 rows as 200 independent business problems.
- Quality assessment is a subjective, reproducible-sample review, not blind human annotation or a full production hallucination benchmark.
- The saved responses assess pre-tool model outputs only. Real order-state grounding and two-step model/tool orchestration are not established by these files.
- Verify the working customer demo (model → order lookup when needed → grounded customer-only answer or actual escalation record), and document startup instructions. No paid hosting is needed for the capstone demonstration.
