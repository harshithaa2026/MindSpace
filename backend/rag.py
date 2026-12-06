import math
import os
import re
from collections import Counter

KNOWLEDGE_BASE = [
    {
        "id": "breathing",
        "title": "Slow breathing for anxiety",
        "text": "Slow breathing can calm the body when you feel anxious or panicky. "
                "Breathe in through the nose for 4 seconds, hold for 4 seconds, and "
                "breathe out slowly for 6 seconds. Repeat for 2 to 5 minutes. If you "
                "feel dizzy, return to normal breathing.",
    },
    {
        "id": "grounding",
        "title": "5-4-3-2-1 grounding",
        "text": "Grounding brings attention back to the present when thoughts race. "
                "Name 5 things you can see, 4 things you can touch, 3 things you can "
                "hear, 2 things you can smell and 1 thing you can taste.",
    },
    {
        "id": "sleep",
        "title": "Better sleep habits",
        "text": "For trouble sleeping, keep a regular bedtime and wake time, avoid "
                "screens and caffeine late in the day, keep the room dark and cool, "
                "and write down worries earlier in the evening so they do not follow "
                "you to bed. If sleep problems last for weeks, speak to a doctor.",
    },
    {
        "id": "low_mood",
        "title": "Small steps when mood is low",
        "text": "When mood is low, big goals feel impossible. Pick one very small step: "
                "a glass of water, a short walk, a shower, or a message to a friend. "
                "Morning sunlight and light movement can help. Low mood that lasts "
                "more than two weeks is a good reason to talk to a doctor or counsellor.",
    },
    {
        "id": "talk",
        "title": "Talking to someone you trust",
        "text": "Sharing how you feel with a friend, family member, teacher or "
                "counsellor can lighten the load. You do not need perfect words. "
                "You can say: I have been having a hard time and I would like you "
                "to listen.",
    },
    {
        "id": "worry_time",
        "title": "Managing constant worry",
        "text": "If worries keep looping, set aside 10 minutes a day as worry time. "
                "Write every worry down, then mark which ones you can act on. Pick "
                "one small action for those, and let the rest wait until tomorrow.",
    },
    {
        "id": "stress_study",
        "title": "Stress from study or work",
        "text": "For stress from exams or work, break tasks into small pieces, study "
                "in 25 minute blocks with 5 minute breaks, sleep properly, and eat "
                "regular meals. Talk to a teacher or manager if the load is too much.",
    },
    {
        "id": "loneliness",
        "title": "Feeling lonely",
        "text": "Loneliness is common and it can change. Try one small contact a day, "
                "such as a message, a call, or joining a class, club or online "
                "community around something you enjoy.",
    },
    {
        "id": "professional_help",
        "title": "When to get professional help",
        "text": "Please see a doctor, psychiatrist or counsellor if feelings last "
                "more than two weeks, affect daily life, or feel too heavy to manage "
                "alone. In India, Tele-MANAS (14416) and KIRAN (1800-599-0019) offer "
                "free mental health support.",
    },
]

STOPWORDS = {
    "the", "a", "an", "and", "or", "to", "of", "in", "on", "is", "it", "i", "my",
    "me", "am", "are", "was", "for", "with", "that", "this", "so", "be", "have",
    "has", "do", "you", "can", "your", "at", "as", "but", "not", "how", "what",
}


def tokenize(text):
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [w for w in words if w not in STOPWORDS and len(w) > 1]


DOC_TOKENS = [tokenize(d["title"] + " " + d["text"]) for d in KNOWLEDGE_BASE]
DOC_COUNT = len(KNOWLEDGE_BASE)
DOC_FREQ = Counter()
for tokens in DOC_TOKENS:
    for term in set(tokens):
        DOC_FREQ[term] += 1


def idf(term):
    return math.log((DOC_COUNT + 1) / (DOC_FREQ.get(term, 0) + 1)) + 1


def vectorise(tokens):
    counts = Counter(tokens)
    total = max(len(tokens), 1)
    return {t: (c / total) * idf(t) for t, c in counts.items()}


DOC_VECTORS = [vectorise(t) for t in DOC_TOKENS]


def cosine(a, b):
    common = set(a) & set(b)
    dot = sum(a[t] * b[t] for t in common)
    norm_a = math.sqrt(sum(v * v for v in a.values()))
    norm_b = math.sqrt(sum(v * v for v in b.values()))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def retrieve(query, top_k=3, min_score=0.05):
    q_vec = vectorise(tokenize(query))
    scored = []
    for doc, vec in zip(KNOWLEDGE_BASE, DOC_VECTORS):
        score = cosine(q_vec, vec)
        if score >= min_score:
            scored.append((score, doc))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [{"score": round(s, 3), **d} for s, d in scored[:top_k]]


SYSTEM_PROMPT = (
    "You are a kind, calm support assistant inside a wellbeing app. "
    "Answer ONLY using the reference notes provided. If the notes do not cover "
    "the question, say so gently and suggest talking to a trusted person or a "
    "counsellor. Never diagnose, never give medical or medication advice, and "
    "never claim to be a therapist. Keep the reply under 120 words, warm and "
    "simple. If the user seems to be in danger, tell them to contact a helpline "
    "or local emergency number."
)


def fallback_answer(chunks):
    if not chunks:
        return ("I am not sure I have a good tip for that. Talking to someone you "
                "trust or a counsellor can really help.")
    lines = ["Here are some notes that may help:"]
    for c in chunks[:2]:
        lines.append(f"{c['title']}: {c['text']}")
    return "\n\n".join(lines)


def generate_answer(message, chunks):
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key or not chunks:
        return fallback_answer(chunks)
    try:
        import anthropic

        client = anthropic.Anthropic(api_key=api_key)
        notes = "\n\n".join(f"[{c['title']}]\n{c['text']}" for c in chunks)
        response = client.messages.create(
            model="claude-sonnet-5-5",
            max_tokens=400,
            system=SYSTEM_PROMPT,
            messages=[{
                "role": "user",
                "content": f"Reference notes:\n{notes}\n\nUser message:\n{message}",
            }],
        )
        return response.content[0].text
    except Exception as e:
        print("AI call failed, using fallback:", e)
        return fallback_answer(chunks)