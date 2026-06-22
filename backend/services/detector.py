"""
Hybrid Ensemble AI Text Detector.

Combines three detection signals for robust classification:
  1. Transformer model (coai/roberta-ai-detector-v2) — deep contextual analysis
  2. Linguistic features — stylometric/statistical patterns
  3. Sentence-level analysis — per-sentence classification

The weighted ensemble produces a final verdict with detailed breakdown.
"""

import torch
import re
from transformers import AutoTokenizer, AutoModelForSequenceClassification
from services.linguistic import analyze_features, compute_linguistic_score

# ──────────────────────────────────────────────
#  Model configuration
# ──────────────────────────────────────────────

MODEL_NAME = "roberta-base-openai-detector"

# Ensemble weights (must sum to 1.0)
WEIGHT_MODEL = 0.60       # Transformer model score
WEIGHT_LINGUISTIC = 0.25  # Linguistic feature score
WEIGHT_SENTENCE = 0.15    # Sentence-level score

# Classification thresholds
THRESHOLD_AI = 0.60       # Above this → AI-Generated
THRESHOLD_HUMAN = 0.40    # Below this → Human-Written
                          # Between → Mixed Content

# ──────────────────────────────────────────────
#  Lazy model loading
# ──────────────────────────────────────────────

_tokenizer = None
_model = None


def _load_model():
    """Lazy-load model and tokenizer to avoid double-loading in Flask debug mode."""
    global _tokenizer, _model
    if _tokenizer is None:
        print(f"[ContentLab] Loading model: {MODEL_NAME}")
        _tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
        _model = AutoModelForSequenceClassification.from_pretrained(MODEL_NAME)
        _model.eval()  # Set to evaluation mode
        print(f"[ContentLab] Model loaded. Labels: {_model.config.id2label}")
    return _tokenizer, _model


# ──────────────────────────────────────────────
#  Main detection function
# ──────────────────────────────────────────────

def detect_text(text: str) -> dict:
    """
    Run the full hybrid ensemble detection pipeline.
    
    Returns a rich analysis object with:
      - result: "AI-Generated" / "Human-Written" / "Mixed Content"
      - confidence: overall confidence percentage
      - model_score: raw transformer model AI probability
      - linguistic_score: combined linguistic feature score
      - sentence_score: proportion of sentences classified as AI
      - features: detailed linguistic feature breakdown
      - sentences: per-sentence classification results
      - word_count / sentence_count: basic stats
    """
    tokenizer, model = _load_model()

    # ── Step 1: Transformer model classification ──
    model_score = _classify_with_model(text, tokenizer, model)

    # ── Step 2: Linguistic feature analysis ──
    features = analyze_features(text)
    linguistic_score = compute_linguistic_score(features)

    # ── Step 3: Sentence-level analysis ──
    sentences_result, sentence_score = _analyze_sentences(text, tokenizer, model)

    # ── Step 4: Weighted ensemble ──
    ensemble_score = (
        WEIGHT_MODEL * model_score +
        WEIGHT_LINGUISTIC * linguistic_score +
        WEIGHT_SENTENCE * sentence_score
    )

    # Determine verdict
    if ensemble_score >= THRESHOLD_AI:
        result = "AI-Generated"
    elif ensemble_score <= THRESHOLD_HUMAN:
        result = "Human-Written"
    else:
        result = "Mixed Content"

    # Confidence is how far from 0.5 the score is (scaled to 0-100)
    confidence = round(abs(ensemble_score - 0.5) * 200, 2)
    # Ensure minimum confidence of the raw distance
    confidence = max(confidence, round(max(ensemble_score, 1 - ensemble_score) * 100, 2))

    # Word and sentence counts
    words = re.findall(r'[a-zA-Z]+(?:\'[a-zA-Z]+)?', text)
    sentence_texts = _split_sentences(text)

    return {
        "result": result,
        "confidence": confidence,
        "ensemble_score": round(ensemble_score, 4),
        "model_score": round(model_score, 4),
        "linguistic_score": round(linguistic_score, 4),
        "sentence_score": round(sentence_score, 4),
        "features": features,
        "sentences": sentences_result,
        "word_count": len(words),
        "sentence_count": len(sentence_texts),
    }


# ──────────────────────────────────────────────
#  Transformer model classification
# ──────────────────────────────────────────────

def _classify_with_model(text: str, tokenizer, model) -> float:
    """
    Classify text using the transformer model.
    Returns the AI-generated probability (0.0 to 1.0).
    """
    inputs = tokenizer(
        text,
        return_tensors="pt",
        truncation=True,
        max_length=512,
        padding=True,
    )

    with torch.no_grad():
        outputs = model(**inputs)

    probabilities = torch.softmax(outputs.logits, dim=1)

    # Determine which label index corresponds to AI-generated
    id2label = model.config.id2label
    ai_index = None
    for idx, label in id2label.items():
        label_lower = label.lower()
        if any(kw in label_lower for kw in ("ai", "generated", "fake", "machine", "chatgpt", "gpt")):
            ai_index = int(idx)
            break

    # Fallback: assume index 1 is AI (common convention)
    if ai_index is None:
        ai_index = 1

    return probabilities[0][ai_index].item()


# ──────────────────────────────────────────────
#  Sentence-level analysis
# ──────────────────────────────────────────────

def _analyze_sentences(text: str, tokenizer, model) -> tuple:
    """
    Classify each sentence individually.
    Returns (list of sentence results, overall sentence-level AI score).
    """
    sentences = _split_sentences(text)

    if len(sentences) < 2:
        # For very short text, use the whole-text classification
        score = _classify_with_model(text, tokenizer, model)
        return [
            {
                "text": text.strip(),
                "label": "AI" if score > 0.5 else "Human",
                "confidence": round(max(score, 1 - score) * 100, 2),
            }
        ], score

    sentence_results = []
    ai_count = 0

    for sentence in sentences:
        # Skip very short sentences (unreliable classification)
        if len(sentence.split()) < 5:
            sentence_results.append({
                "text": sentence,
                "label": "Too short",
                "confidence": 0.0,
            })
            continue

        score = _classify_with_model(sentence, tokenizer, model)
        is_ai = score > 0.5

        if is_ai:
            ai_count += 1

        sentence_results.append({
            "text": sentence,
            "label": "AI" if is_ai else "Human",
            "confidence": round(max(score, 1 - score) * 100, 2),
        })

    # Calculate the overall sentence-level AI ratio
    classifiable = [s for s in sentence_results if s["label"] != "Too short"]
    if classifiable:
        sentence_score = ai_count / len(classifiable)
    else:
        sentence_score = 0.5

    return sentence_results, sentence_score


def _split_sentences(text: str) -> list:
    """Split text into sentences."""
    sentences = re.split(r'(?<=[.!?])\s+', text.strip())
    return [s.strip() for s in sentences if len(s.strip()) > 3]