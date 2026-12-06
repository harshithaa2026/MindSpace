from flask import Flask, request, jsonify
from flask_cors import CORS
from datetime import datetime, date, timedelta

from rag import retrieve, generate_answer

app = Flask(__name__)
CORS(app)

# In-memory storage. Replace with SQLite later.
checkins = []
journal_entries = []
trusted_friends = []
message_log = []

HELPLINES = [
    {"country": "India", "name": "Tele-MANAS", "number": "14416"},
    {"country": "India", "name": "KIRAN", "number": "1800-599-0019"},
    {"country": "USA", "name": "988 Suicide and Crisis Lifeline", "number": "988"},
]

FRIEND_MESSAGE = (
    "Hi {name}, I'm having a hard time right now and could use a friend. "
    "Could you check in on me when you can?"
)

# ---------- PHQ-9 screening ----------
PHQ9_QUESTIONS = [
    "Little interest or pleasure in doing things",
    "Feeling down, depressed, or hopeless",
    "Trouble falling or staying asleep, or sleeping too much",
    "Feeling afraid,as if something awful might happen",
    "Becoming easily annoyed or irritable",
    "Feeling bad about yourself, or that you are a failure",
    "Trouble concentrating on things",
    "Moving or speaking very slowly, or being fidgety and restless",
    "Thoughts that you would be better off dead, or of hurting yourself",
]


def phq9_level(answers):
    # answers: list of 9 numbers, each 0 to 3
    total = sum(answers)
    item9 = answers[8]
    if item9 >= 1 or total >= 20:
        return "high", total
    if total >= 10:
        return "medium", total
    return "low", total


def severity_label(total):
    if total <= 4:
        return "minimal"
    if total <= 9:
        return "mild"
    if total <= 14:
        return "moderate"
    if total <= 19:
        return "moderately severe"
    return "severe"


# ---------- Simple journal mood analysis ----------
NEGATIVE_WORDS = {
    "sad", "tired", "alone", "lonely", "anxious", "worried", "hopeless",
    "empty", "angry", "stressed", "scared", "crying", "worthless", "hurt",
}
POSITIVE_WORDS = {
    "happy", "good", "great", "calm", "grateful", "excited", "proud",
    "relaxed", "better", "hopeful", "loved", "peaceful", "fun",
}
CRISIS_PHRASES = [
    "kill myself", "end my life", "want to die", "suicide",
    "better off dead", "hurt myself", "no reason to live",
]


def analyse_text(text):
    lowered = text.lower()
    words = [w.strip(".,!?;:\"'") for w in lowered.split()]
    neg = sum(1 for w in words if w in NEGATIVE_WORDS)
    pos = sum(1 for w in words if w in POSITIVE_WORDS)
    crisis = any(p in lowered for p in CRISIS_PHRASES)
    if crisis:
        mood = "crisis"
    elif neg > pos:
        mood = "low"
    elif pos > neg:
        mood = "good"
    else:
        mood = "neutral"
    score = pos - neg
    return mood, score, crisis


# ---------- Streak ----------
def current_streak():
    days = {datetime.fromisoformat(c["time"]).date() for c in checkins}
    days |= {datetime.fromisoformat(j["time"]).date() for j in journal_entries}
    streak = 0
    day = date.today()
    if day not in days:
        day = day - timedelta(days=1)
    while day in days:
        streak += 1
        day = day - timedelta(days=1)
    return streak


# ---------- Routes ----------
@app.route("/api/phq9/questions")
def phq9_questions():
    return jsonify(PHQ9_QUESTIONS)


@app.route("/api/phq9", methods=["POST"])
def submit_phq9():
    data = request.get_json()
    answers = data.get("answers") if data else None
    if (not isinstance(answers, list) or len(answers) != 9
            or any(a not in (0, 1, 2, 3) for a in answers)):
        return jsonify({"error": "send 9 answers, each 0 to 3"}), 400
    level, total = phq9_level(answers)
    entry = {
        "id": len(checkins) + 1,
        "time": datetime.now().isoformat(),
        "type": "phq9",
        "score": total,
        "severity": severity_label(total),
        "risk": level,
    }
    checkins.append(entry)
    response = {"checkin": entry, "streak": current_streak()}
    if level == "high":
        response["helplines"] = HELPLINES
        response["friends"] = [f for f in trusted_friends if not f["messaged"]]
    return jsonify(response), 201


@app.route("/api/journal", methods=["POST"])
def add_journal():
    data = request.get_json()
    text = (data or {}).get("text", "").strip()
    if not text:
        return jsonify({"error": "text is required"}), 400
    mood, score, crisis = analyse_text(text)
    entry = {
        "id": len(journal_entries) + 1,
        "time": datetime.now().isoformat(),
        "text": text,
        "mood": mood,
        "score": score,
    }
    journal_entries.append(entry)
    response = {"entry": entry, "streak": current_streak()}
    if crisis:
        response["helplines"] = HELPLINES
        response["friends"] = [f for f in trusted_friends if not f["messaged"]]
    return jsonify(response), 201


@app.route("/api/journal", methods=["GET"])
def list_journal():
    return jsonify(list(reversed(journal_entries)))


@app.route("/api/history")
def history():
    points = []
    for c in checkins:
        points.append({"time": c["time"], "kind": "PHQ-9", "value": c["score"]})
    for j in journal_entries:
        points.append({"time": j["time"], "kind": "Journal", "value": j["score"]})
    points.sort(key=lambda p: p["time"])
    return jsonify({"points": points, "streak": current_streak()})


@app.route("/api/friends", methods=["GET"])
def list_friends():
    return jsonify(trusted_friends)


@app.route("/api/friends", methods=["POST"])
def add_friend():
    data = request.get_json()
    if not data or not data.get("name") or not data.get("phone"):
        return jsonify({"error": "name and phone are required"}), 400
    if len(trusted_friends) >= 2:
        return jsonify({"error": "you can save up to 2 friends"}), 400
    friend = {
        "id": (max([f["id"] for f in trusted_friends]) + 1) if trusted_friends else 1,
        "name": data["name"],
        "phone": data["phone"],
        "messaged": False,
    }
    trusted_friends.append(friend)
    return jsonify(friend), 201


@app.route("/api/friends/<int:friend_id>", methods=["DELETE"])
def remove_friend(friend_id):
    global trusted_friends
    trusted_friends = [f for f in trusted_friends if f["id"] != friend_id]
    return jsonify({"status": "removed"})


@app.route("/api/friends/<int:friend_id>/message", methods=["POST"])
def message_friend(friend_id):
    # Runs only after the user taps "Yes, message my friend".
    friend = next((f for f in trusted_friends if f["id"] == friend_id), None)
    if not friend:
        return jsonify({"error": "friend not found"}), 404
    if friend["messaged"]:
        return jsonify({"error": "already messaged once"}), 409
    text = FRIEND_MESSAGE.format(name=friend["name"])
    # Connect an SMS service such as Twilio here to send for real.
    # The message never includes check-in answers or scores.
    message_log.append({"to": friend["phone"], "text": text,
                        "time": datetime.now().isoformat()})
    friend["messaged"] = True
    return jsonify({"status": "message sent", "text": text})


@app.route("/api/helplines")
def helplines():
    return jsonify(HELPLINES)


# ---------- RAG safe-space chat ----------
CRISIS_REPLY = (
    "I am really glad you told me. What you are feeling matters, and you "
    "deserve support from a real person right now. Please contact one of the "
    "free helplines shown, or your local emergency number if you are in danger."
)


@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.get_json()
    message = (data or {}).get("message", "").strip()
    if not message:
        return jsonify({"error": "message is required"}), 400

    # Safety first: crisis check happens before any retrieval or AI call.
    mood, score, crisis = analyse_text(message)
    if crisis:
        return jsonify({
            "reply": CRISIS_REPLY,
            "crisis": True,
            "sources": [],
            "helplines": HELPLINES,
            "friends": [f for f in trusted_friends if not f["messaged"]],
        })

    chunks = retrieve(message)
    reply = generate_answer(message, chunks)
    return jsonify({
        "reply": reply,
        "crisis": False,
        "sources": [{"id": c["id"], "title": c["title"]} for c in chunks],
    })


if __name__ == "__main__":
    app.run(debug=True)