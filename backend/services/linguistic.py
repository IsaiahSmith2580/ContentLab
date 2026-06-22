"""
Linguistic Feature Analysis Module for AI Text Detection.

Computes stylometric and statistical features that help distinguish
human-written text from AI-generated text. These features exploit
fundamental differences in how humans and language models produce text:

- Humans write with variable sentence lengths (high burstiness)
- Humans use more diverse vocabulary relative to text length
- AI text tends to be more uniform and predictable in structure
"""

import math
import re
from collections import Counter


def analyze_features(text: str) -> dict:
    """
    Analyze linguistic features of the given text.
    Returns a dict of feature names to {value, score, label} objects.
    
    Each 'score' is normalized 0-1 where:
      0.0 = strongly human-like
      1.0 = strongly AI-like
    """
    sentences = _split_sentences(text)
    words = _tokenize_words(text)

    if len(words) < 10 or len(sentences) < 2:
        # Not enough text for meaningful analysis
        return _default_features()

    features = {}
    features["burstiness"] = _compute_burstiness(sentences)
    features["vocabulary_diversity"] = _compute_vocabulary_diversity(words)
    features["sentence_length_variance"] = _compute_sentence_length_variance(sentences)
    features["perplexity_estimate"] = _compute_perplexity_estimate(words)
    features["stop_word_ratio"] = _compute_stop_word_ratio(words)

    return features


def compute_linguistic_score(features: dict) -> float:
    """
    Combine all linguistic feature scores into a single AI-likelihood score.
    Returns 0.0 (human) to 1.0 (AI).
    """
    if not features:
        return 0.5

    weights = {
        "burstiness": 0.30,
        "vocabulary_diversity": 0.25,
        "sentence_length_variance": 0.20,
        "perplexity_estimate": 0.15,
        "stop_word_ratio": 0.10,
    }

    weighted_sum = 0.0
    total_weight = 0.0

    for name, weight in weights.items():
        if name in features:
            weighted_sum += features[name]["score"] * weight
            total_weight += weight

    if total_weight == 0:
        return 0.5

    return weighted_sum / total_weight


# ──────────────────────────────────────────────
#  Individual feature computations
# ──────────────────────────────────────────────

def _compute_burstiness(sentences: list) -> dict:
    """
    Burstiness measures the variation in sentence lengths.
    Humans write with 'bursts' — some sentences short, some long.
    AI tends toward uniform sentence lengths.
    
    Low burstiness → AI-like (score closer to 1.0)
    High burstiness → Human-like (score closer to 0.0)
    """
    lengths = [len(_tokenize_words(s)) for s in sentences]

    if len(lengths) < 2:
        return {"value": 0.0, "score": 0.5, "label": "Insufficient data"}

    mean_len = sum(lengths) / len(lengths)
    if mean_len == 0:
        return {"value": 0.0, "score": 0.5, "label": "Insufficient data"}

    variance = sum((l - mean_len) ** 2 for l in lengths) / len(lengths)
    std_dev = math.sqrt(variance)

    # Coefficient of variation (normalized)
    cv = std_dev / mean_len

    # Map CV to score: CV < 0.3 → AI-like, CV > 0.7 → human-like
    # Using sigmoid-like mapping
    score = 1.0 - _sigmoid_map(cv, center=0.5, steepness=6.0)

    if score > 0.65:
        label = "Low — uniform lengths (AI-like)"
    elif score < 0.35:
        label = "High — varied lengths (Human-like)"
    else:
        label = "Moderate"

    return {"value": round(cv, 3), "score": round(score, 3), "label": label}


def _compute_vocabulary_diversity(words: list) -> dict:
    """
    Type-Token Ratio (TTR): unique words / total words.
    Humans tend to use more diverse vocabulary.
    AI tends to repeat the same words/phrases more.
    
    Low TTR → AI-like (score closer to 1.0)
    High TTR → Human-like (score closer to 0.0)
    """
    if not words:
        return {"value": 0.0, "score": 0.5, "label": "Insufficient data"}

    lower_words = [w.lower() for w in words]

    # Use Moving Average TTR (MATTR) for length independence
    # Window size of 50 words
    window = min(50, len(lower_words))
    if len(lower_words) <= window:
        ttr = len(set(lower_words)) / len(lower_words)
    else:
        ttrs = []
        for i in range(len(lower_words) - window + 1):
            chunk = lower_words[i:i + window]
            ttrs.append(len(set(chunk)) / len(chunk))
        ttr = sum(ttrs) / len(ttrs)

    # Map TTR to score: TTR < 0.4 → AI-like, TTR > 0.7 → human-like
    score = 1.0 - _sigmoid_map(ttr, center=0.55, steepness=8.0)

    if score > 0.65:
        label = "Low diversity (AI-like)"
    elif score < 0.35:
        label = "High diversity (Human-like)"
    else:
        label = "Moderate diversity"

    return {"value": round(ttr, 3), "score": round(score, 3), "label": label}


def _compute_sentence_length_variance(sentences: list) -> dict:
    """
    Standard deviation of sentence lengths (in words).
    AI produces sentences of similar length; humans vary widely.
    
    Low variance → AI-like (score closer to 1.0)
    High variance → Human-like (score closer to 0.0)
    """
    lengths = [len(_tokenize_words(s)) for s in sentences]

    if len(lengths) < 2:
        return {"value": 0.0, "score": 0.5, "label": "Insufficient data"}

    mean_len = sum(lengths) / len(lengths)
    variance = sum((l - mean_len) ** 2 for l in lengths) / len(lengths)
    std_dev = math.sqrt(variance)

    # Map std_dev to score: < 3 → AI-like, > 8 → human-like
    score = 1.0 - _sigmoid_map(std_dev, center=5.5, steepness=0.5)

    if score > 0.65:
        label = "Low variance (AI-like)"
    elif score < 0.35:
        label = "High variance (Human-like)"
    else:
        label = "Moderate variance"

    return {"value": round(std_dev, 2), "score": round(score, 3), "label": label}


def _compute_perplexity_estimate(words: list) -> dict:
    """
    Estimates text predictability using bigram repetition patterns.
    AI text has more repeated bigram patterns → lower 'perplexity'.
    Human text is less predictable → higher 'perplexity'.
    
    Low perplexity → AI-like (score closer to 1.0)
    High perplexity → Human-like (score closer to 0.0)
    """
    if len(words) < 5:
        return {"value": 0.0, "score": 0.5, "label": "Insufficient data"}

    lower_words = [w.lower() for w in words]
    bigrams = [(lower_words[i], lower_words[i + 1]) for i in range(len(lower_words) - 1)]

    if not bigrams:
        return {"value": 0.0, "score": 0.5, "label": "Insufficient data"}

    # Bigram uniqueness ratio
    unique_ratio = len(set(bigrams)) / len(bigrams)

    # Also look at hapax legomena (words appearing only once)
    word_counts = Counter(lower_words)
    hapax_ratio = sum(1 for c in word_counts.values() if c == 1) / len(word_counts) if word_counts else 0

    # Combine both signals
    perplexity_proxy = (unique_ratio * 0.6) + (hapax_ratio * 0.4)

    # Map: low uniqueness → AI-like, high uniqueness → human-like
    score = 1.0 - _sigmoid_map(perplexity_proxy, center=0.65, steepness=8.0)

    if score > 0.65:
        label = "Predictable patterns (AI-like)"
    elif score < 0.35:
        label = "Unpredictable patterns (Human-like)"
    else:
        label = "Moderate predictability"

    return {"value": round(perplexity_proxy, 3), "score": round(score, 3), "label": label}


def _compute_stop_word_ratio(words: list) -> dict:
    """
    Ratio of stop words (function words) to total words.
    AI text sometimes uses proportionally more filler/function words.
    
    Scoring is less aggressive since stop word ratio varies naturally.
    """
    if not words:
        return {"value": 0.0, "score": 0.5, "label": "Insufficient data"}

    lower_words = [w.lower() for w in words]
    stop_count = sum(1 for w in lower_words if w in _STOP_WORDS)
    ratio = stop_count / len(lower_words)

    # Stop word ratio is a softer signal — normal range is 0.35-0.50
    # AI tends toward slightly higher (0.45+)
    score = _sigmoid_map(ratio, center=0.43, steepness=15.0)

    if score > 0.65:
        label = "High stop-word usage (AI-like)"
    elif score < 0.35:
        label = "Low stop-word usage (Human-like)"
    else:
        label = "Normal range"

    return {"value": round(ratio, 3), "score": round(score, 3), "label": label}


# ──────────────────────────────────────────────
#  Helper functions
# ──────────────────────────────────────────────

def _split_sentences(text: str) -> list:
    """Split text into sentences using regex-based approach."""
    # Split on sentence-ending punctuation followed by whitespace or end
    sentences = re.split(r'(?<=[.!?])\s+', text.strip())
    # Filter out empty strings and very short fragments
    return [s.strip() for s in sentences if len(s.strip()) > 3]


def _tokenize_words(text: str) -> list:
    """Extract words from text (alphabetic tokens only)."""
    return re.findall(r'[a-zA-Z]+(?:\'[a-zA-Z]+)?', text)


def _sigmoid_map(value: float, center: float = 0.5, steepness: float = 10.0) -> float:
    """Map a value to 0-1 range using a sigmoid function centered at 'center'."""
    x = (value - center) * steepness
    # Clamp to avoid overflow
    x = max(-20, min(20, x))
    return 1.0 / (1.0 + math.exp(-x))


def _default_features() -> dict:
    """Return default features when text is too short for analysis."""
    default = {"value": 0.0, "score": 0.5, "label": "Insufficient text"}
    return {
        "burstiness": dict(default),
        "vocabulary_diversity": dict(default),
        "sentence_length_variance": dict(default),
        "perplexity_estimate": dict(default),
        "stop_word_ratio": dict(default),
    }


# Common English stop words
_STOP_WORDS = frozenset({
    "a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for",
    "of", "with", "by", "from", "is", "are", "was", "were", "be", "been",
    "being", "have", "has", "had", "do", "does", "did", "will", "would",
    "could", "should", "may", "might", "shall", "can", "need", "must",
    "that", "which", "who", "whom", "this", "these", "those", "it", "its",
    "he", "she", "they", "we", "you", "i", "me", "him", "her", "us",
    "them", "my", "your", "his", "our", "their", "what", "where", "when",
    "how", "why", "if", "then", "so", "no", "not", "nor", "as", "very",
    "just", "about", "also", "more", "some", "any", "such", "into", "over",
    "after", "before", "between", "under", "again", "further", "once",
    "here", "there", "all", "each", "every", "both", "few", "many",
    "most", "other", "than", "too", "only", "own", "same", "up", "down",
})
