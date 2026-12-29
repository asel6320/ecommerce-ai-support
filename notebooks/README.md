# Notebooks

- ecommerce_demo_colab.ipynb: corrected one-process Colab prototype using the saved adapter, PostgreSQL and FastAPI. Its code has no saved outputs or tokens.
- Before final submission, add the original fine-tuning notebook exported from Google Colab as 01_training.ipynb (clear all outputs, especially credentials). Add the original evaluation notebook as 02_evaluation.ipynb if available. The original training notebook itself was not supplied with the project's source archive; this submission does not fabricate its training logs or hyperparameters.

The saved evaluation CSVs in results/ are the original matched test outputs and can be recomputed with scripts/evaluate_saved.py. There is no need to retrain the adapter to run the demo.
