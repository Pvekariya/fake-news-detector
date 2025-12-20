import torch
import re
import string
from transformers import DistilBertTokenizerFast, DistilBertForSequenceClassification

MODEL_PATH = "backend/models/fake_news_model"

# -------------------------------------------------------
# LOAD TOKENIZER + MODEL
# -------------------------------------------------------
try:
    tokenizer = DistilBertTokenizerFast.from_pretrained(MODEL_PATH)
    model = DistilBertForSequenceClassification.from_pretrained(MODEL_PATH)
except Exception as e:
    print(f"CRITICAL ERROR: Could not load model from {MODEL_PATH}.")
    raise e

# -------------------------------------------------------
# DEVICE SETUP
# -------------------------------------------------------
if torch.backends.mps.is_available():
    device = torch.device("mps")
elif torch.cuda.is_available():
    device = torch.device("cuda")
else:
    device = torch.device("cpu")

model.to(device)
model.eval()

# -------------------------------------------------------
# TEXT CLEANING
# -------------------------------------------------------
def wordopt(text: str) -> str:
    text = text.lower()
    text = re.sub(r'\[.*?\]', '', text)
    text = re.sub(r"\\W", " ", text)
    text = re.sub(r'https?://\S+|www\.\S+', '', text)
    text = re.sub(r'<.*?>+', '', text)
    text = re.sub(r'[%s]' % re.escape(string.punctuation), '', text)
    text = re.sub(r'\n', ' ', text)
    text = re.sub(r'\w*\d\w*', '', text)
    return text.strip()

# -------------------------------------------------------
# PREDICTION LOGIC (LABELS FIXED!)
# -------------------------------------------------------
def get_fake_probability(title: str, content: str):
    raw_text = (title + " " + content).strip()
    if not raw_text:
        return 0.5, "Empty input text"

    clean_text = wordopt(raw_text)
    if not clean_text:
        clean_text = raw_text

    inputs = tokenizer(
        clean_text,
        return_tensors="pt",
        truncation=True,
        padding=True,
        max_length=512
    ).to(device)

    with torch.no_grad():
        outputs = model(**inputs)

    probs = torch.softmax(outputs.logits, dim=1).cpu().numpy()[0]

    # -------------------------------------------------------
    # IMPORTANT:
    # Your model is producing reversed classes:
    # class 0 = FAKE
    # class 1 = REAL
    # So we must invert.
    # -------------------------------------------------------
    INVERT_LABELS = True  # <-- FIXED for your model

    if INVERT_LABELS:
        fake_prob = float(probs[0])  # class 0 = FAKE
    else:
        fake_prob = float(probs[1])  # class 1 = FAKE (normal models)

    # DEBUG PRINT
    print(
        f"[DEBUG] TEXT: {clean_text[:40]}..."
        f" | RAW P0(FAKE): {probs[0]:.4f}"
        f" | RAW P1(REAL): {probs[1]:.4f}"
        f" | FINAL FAKE_PROB: {fake_prob:.4f}"
    )

    warning = "Input too short" if len(clean_text.split()) < 5 else None
    return fake_prob, warning