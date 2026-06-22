"""
Test script for the ContentLab Hybrid Ensemble Detector.
Tests the full pipeline with known AI-generated and human-written samples.
"""

import sys, json
sys.path.insert(0, r'c:\Users\ISAIAH\Desktop\ContentLab\backend')

from services.detector import detect_text

def test(label, text):
    print(f"\n{'='*60}")
    print(f"  {label}")
    print(f"{'='*60}")
    print(f"  Text: {text[:80]}...")
    print()
n
    result = detect_text(text)

    print(f"  VERDICT:    {result['result']}")
    print(f"  Confidence: {result['confidence']}%")
    print(f"  Ensemble:   {result['ensemble_score']}")
    print()
    print(f"  Model Score:      {result['model_score']}")
    print(f"  Linguistic Score: {result['linguistic_score']}")
    print(f"  Sentence Score:   {result['sentence_score']}")
    print()
    print(f"  Words: {result['word_count']}  |  Sentences: {result['sentence_count']}")
    print()

    print("  Linguistic Features:")
    for name, feat in result['features'].items():
        print(f"    {name:30s}  value={feat['value']:<8}  score={feat['score']:<8}  {feat['label']}")

    print()
    print("  Sentence-Level Breakdown:")
    for i, sent in enumerate(result['sentences'], 1):
        tag = sent['label']
        conf = sent['confidence']
        snippet = sent['text'][:60] + ("..." if len(sent['text']) > 60 else "")
        print(f"    [{i}] {tag:6s} ({conf:5.1f}%) — {snippet}")

    print()


# ── Test samples ──

ai_text = (
    "Artificial intelligence has revolutionized the way we interact with technology. "
    "From natural language processing to computer vision, AI systems are becoming "
    "increasingly sophisticated. These advancements have led to significant improvements "
    "in healthcare, education, and various other sectors. The potential applications of AI "
    "are virtually limitless, and researchers continue to push the boundaries of what is "
    "possible. Machine learning algorithms can now process vast amounts of data with "
    "remarkable accuracy, enabling breakthroughs that were previously unimaginable."
)

human_text = (
    "so yeah i was just sitting there right and my cat literally knocked over my coffee "
    "all over my keyboard lol. had to buy a new one which sucked but whatever. anyway "
    "does anyone know a good place to get tacos around here? been craving them all week "
    "and the place i usually go to closed down last month. also my sister's birthday is "
    "coming up and i have NO idea what to get her. she's super picky about everything."
)

mixed_text = (
    "The implementation of renewable energy solutions represents a critical step toward "
    "achieving global sustainability goals. Solar and wind power technologies have seen "
    "significant cost reductions over the past decade. "
    "but honestly idk if my landlord would even let me put solar panels up lol. "
    "he got mad when i painted my door a different color so yeah thats probably not happening. "
    "Nevertheless, the transition to clean energy sources remains an imperative for "
    "governments and corporations alike, requiring substantial investment in infrastructure "
    "and policy frameworks to facilitate widespread adoption."
)

if __name__ == "__main__":
    test("AI-GENERATED TEXT", ai_text)
    test("HUMAN-WRITTEN TEXT", human_text)
    test("MIXED CONTENT", mixed_text)
