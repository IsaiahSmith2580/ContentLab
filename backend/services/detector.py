"""
Hybrid Ensemble AI Text Detector.

Combines three detection signals for robust classification:
  1. HuggingFace Inference API (roberta-base-openai-detector) — deep contextual analysis
  2. Linguistic features — stylometric/statistical patterns
  3. Sentence-level analysis — per-sentence classification

The weighted ensemble produces a final verdict with detailed breakdown.

NOTE: Uses the HuggingFace Inference API instead of loading the model locally,
      making it compatible with memory-constrained hosting (e.g. Render free tier).
"""

import os
import re
import requests
from services.linguistic import analyze_features, compute_linguistic_score

# ──────────────────────────────────────────────
#  Model configuration
# ──────────────────────────────────────────────

MODEL_NAME = "roberta-base-openai-detector"
HF_API_URL = f"https://api-inference.huggingface.co/models/{MODEL_NAME}"
HF_TOKEN = os.environ.get("HF_TOKEN", "")  # Optional: set for higher rate limits

# Ensemble weights (must sum to 1.0)
WEIGHT_MODEL = 0.60       # Transformer model score
WEIGHT_LINGUISTIC = 0.25  # Linguistic feature score
WEIGHT_SENTENCE = 0.15    # Sentence-level score

# Classification thresholds
THRESHOLD_AI = 0.60       # Above this → AI-Generated
THRESHOLD_HUMAN = 0.40    # Below this → Human-Written
                          # Between → Mixed Content


# ──────────────────────────────────────────────
#  HuggingFace Inference API helper
# ──────────────────────────────────────────────

def _query_hf_api(text: str) -> list:
    """
    Query the HuggingFace Inference API for text classification.
    Returns a list of label-score dicts, e.g.:
      [{"label": "Fake", "score": 0.85}, {"label": "Real", "score": 0.15}]
    """
    headers = {}
    if HF_TOKEN:
        headers["Authorization"] = f"Bearer {HF_TOKEN}"

    # Truncate to ~512 tokens worth (~2000 chars) to match model's max length
    truncated = text[:2000]

    payload = {"inputs": truncated}

    try:
        response = requests.post(HF_API_URL, headers=headers, json=payload, timeout=60)

        # Handle model loading (cold start on HF side)
        if response.status_code == 503:
            # Model is loading, wait and retry once
            import time
            wait_time = response.json().get("estimated_time", 30)
            print(f"[ContentLab] Model loading on HF, waiting {wait_time}s...")
            time.sleep(min(wait_time, 45))
            response = requests.post(HF_API_URL, headers=headers, json=payload, timeout=60)

        response.raise_for_status()
        result = response.json()

        # API returns [[{label, score}, ...]] for single input
        if isinstance(result, list) and len(result) > 0:
            if isinstance(result[0], list):
                return result[0]
            return result

    except Exception as e:
        print(f"[ContentLab] HF API error: {e}")

    return []


def _extract_ai_score(api_result: list) -> float:
    """
    Extract the AI-generated probability from the HF API result.
    The roberta-base-openai-detector uses "Fake" for AI and "Real" for human.
    """
    if not api_result:
        return 0.5  # Fallback to uncertain

    for item in api_result:
        label = item.get("label", "").lower()
        if label in ("fake", "ai", "generated", "machine", "chatgpt", "gpt"):
            return item.get("score", 0.5)

    # If no AI label found, try to infer from "Real" label
    for item in api_result:
        label = item.get("label", "").lower()
        if label in ("real", "human"):
            return 1.0 - item.get("score", 0.5)

    return 0.5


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
    # ── Step 1: Transformer model classification via HF API ──
    api_result = _query_hf_api(text)
    model_score = _extract_ai_score(api_result)

    # ── Step 2: Linguistic feature analysis ──
    features = analyze_features(text)
    linguistic_score = compute_linguistic_score(features)

    # ── Step 3: Sentence-level analysis ──
    sentences_result, sentence_score = _analyze_sentences(text)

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
#  Sentence-level analysis
# ──────────────────────────────────────────────

def _analyze_sentences(text: str) -> tuple:
    """
    Classify each sentence individually via the HF API.
    Returns (list of sentence results, overall sentence-level AI score).
    """
    sentences = _split_sentences(text)

    if len(sentences) < 2:
        # For very short text, use the whole-text classification
        api_result = _query_hf_api(text)
        score = _extract_ai_score(api_result)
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

        api_result = _query_hf_api(sentence)
        score = _extract_ai_score(api_result)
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