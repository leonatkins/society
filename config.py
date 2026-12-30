import math
import os

from dotenv import load_dotenv

load_dotenv()

BASE_URL = os.environ["LM_STUDIO_BASE_URL"]
API_KEY = os.environ["LM_STUDIO_API_KEY"]
MODEL_ID = os.environ["LM_STUDIO_MODEL_ID"]

MAX_RETRIES = int(os.getenv("MAX_RETRIES", "2"))
if MAX_RETRIES < 0:
    raise ValueError("MAX_RETRIES must be a non-negative integer")

INFERENCE_TIMEOUT = float(os.getenv("INFERENCE_TIMEOUT", "120.0"))
if not math.isfinite(INFERENCE_TIMEOUT) or INFERENCE_TIMEOUT <= 0:
    raise ValueError("INFERENCE_TIMEOUT must be finite and positive")
