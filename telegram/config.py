# Central configuration for the Telegram IELTS Speaking bot

# ASR
ASR_MODEL_SIZE = "small"
ASR_LANGUAGE = "en"

# LLM
LLM_MODEL = "gpt-4o-mini"
LLM_MAX_OUTPUT_TOKENS = 400

# UX / Safety limits
MAX_AUDIO_DURATION_SEC = 120          # Telegram voice duration gate
MIN_DURATION_FOR_FULL_EVAL_SEC = 35   # Below this -> brief guidance only
MIN_WORDS_FOR_FULL_EVAL = 60          # Below this -> brief guidance only

# Audio conversion
TARGET_SAMPLE_RATE = "16000"
TARGET_CHANNELS = "1"
