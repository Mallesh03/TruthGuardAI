import os
import sys
from pathlib import Path


# Keep tests deterministic and lightweight by avoiding heavyweight model loads.
os.environ["TRUTHGUARD_ALLOW_MODEL_FALLBACK"] = "true"
os.environ["TRUTHGUARD_FAKE_NEWS_MODEL_PATH"] = "./ai_models/nonexistent_fake_model"
os.environ["TRUTHGUARD_CLAIM_CLASSIFIER_MODEL_PATH"] = "./ai_models/nonexistent_claim_model"


BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
