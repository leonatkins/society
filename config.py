import os

from dotenv import load_dotenv

load_dotenv()

BASE_URL = os.environ["LM_STUDIO_BASE_URL"]
API_KEY = os.environ["LM_STUDIO_API_KEY"]
MODEL_ID = os.environ["LM_STUDIO_MODEL_ID"]
