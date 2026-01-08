from flask import Flask, render_template, request, session
import os
import json
import re
import random
import openai

# Load .env file if python-dotenv is installed (optional, for local development)
try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    # python-dotenv not installed; environment variables will be read from the process environment
    pass

# Default model; override with OPENAI_MODEL env var if desired
DEFAULT_MODEL = os.getenv("OPENAI_MODEL", "gpt-3.5-turbo")

app = Flask(__name__)
# Secret key for session storage (used for conversation history)
app.secret_key = os.getenv('FLASK_SECRET', os.urandom(24))

# Configure OpenAI API key from environment variable
openai.api_key = os.getenv("OPENAI_API_KEY")

# Determine whether to use a mock fallback when no API key is present
USE_MOCK_AI = not bool(openai.api_key) or os.getenv("USE_MOCK_AI") == "1"

# Helpful debug log when running locally (non-sensitive)
if USE_MOCK_AI:
    print("[INFO] Running in MOCK AI mode; set OPENAI_API_KEY to enable real AI.")
else:
    print("[INFO] OPENAI_API_KEY found; using real AI service.")



# Legacy prompt generator removed — use `get_ai_feedback` for current, structured feedback.


def generate_mock_feedback(text, level="Beginner", mode="Grammar"):
    """Generate friendly, varied professor-style mock feedback for demo mode.

    Returns a dict matching the real AI's schema: corrected_sentence, explanation, natural_sentence,
    learning_tip, encouragement.
    The function uses small heuristics and randomized phrasing to feel natural and non-repetitive.
    """

    raw = (text or "").strip()
    if not raw:
        return {
            "corrected_sentence": "",
            "explanation": "Please type a short sentence for feedback.",
            "natural_sentence": "",
            "learning_tip": "Write a one-line example and try again.",
            "encouragement": "You're off to a great start — give it a try!",
        }

    # small rule-based corrections
    common = {
        "goed": "went",
        "i are": "I am",
        "i is": "I am",
        "he have": "he has",
        "she dont": "she doesn't",
        "dont": "don't",
        "cant": "can't",
    }

    lowered = raw.lower()
    corrected = raw
    applied = []
    for k, v in common.items():
        if k in lowered:
            # simple replace preserving case for first letter
            corrected = re.sub(re.escape(k), v, corrected, flags=re.IGNORECASE)
            applied.append((k, v))

    # Capitalization and punctuation
    corrected = corrected.strip()
    if corrected and corrected[0].islower():
        corrected = corrected[0].upper() + corrected[1:]
    if corrected and corrected[-1] not in '.!?':
        corrected = corrected + '.'

    # Natural variation for fluency or vocabulary modes
    natural = corrected
    if mode.capitalize() == 'Fluency':
        variants = [
            lambda s: s,
            lambda s: ('Yesterday, ' + s[0].lower() + s[1:]) if 'yesterday' in s.lower() else s,
            lambda s: s.replace('I am', "I'm").replace("do not", "don't").replace('do not', "don't"),
        ]
        natural = random.choice(variants)(corrected)
    elif mode.capitalize() == 'Vocabulary':
        synonyms = {'went': 'visited', 'store': 'shop', 'good': 'helpful', 'nice': 'pleasant'}
        nat = corrected
        for k, v in synonyms.items():
            nat = re.sub(rf'\b{k}\b', v, nat, flags=re.IGNORECASE)
        natural = nat

    # Compose explanation with gentle professor voice
    level = (level or 'Beginner').capitalize()
    phrases = {
        'encouragement': [
            "Nice effort — small mistakes are how you learn.",
            "Well done — you're making progress.",
            "Good job — keep practicing regularly.",
            "You're improving; small steps make a big difference.",
        ],
        'openers': [
            "Good attempt.",
            "Nice try.",
            "That's a solid start.",
            "Great effort.",
        ],
        'why_templates': [
            "I changed '{wrong}' to '{right}' because {reason}.",
            "We usually say '{right}' instead of '{wrong}' in this context because {reason}.",
            "The form '{right}' is the standard choice here; '{wrong}' is not correct because {reason}.",
        ],
    }

    explanation_parts = []
    opener = random.choice(phrases['openers'])
    explanation_parts.append(opener)

    if applied:
        # give a focused correction for the first applied change
        wrong, right = applied[0]
        wrong_disp = wrong
        reason = 'it is an irregular past-tense form' if wrong.strip() == 'goed' else 'it is not the standard form in English'
        why = random.choice(phrases['why_templates']).format(wrong=wrong_disp, right=right, reason=reason)
        explanation_parts.append(why)
    else:
        # No clear common replacement — default gentle guidance
        if mode.capitalize() == 'Grammar':
            explanation_parts.append("I adjusted punctuation and minor wording for clarity.")
        elif mode.capitalize() == 'Fluency':
            explanation_parts.append("I suggested a slightly different order or phrasing to sound more natural.")
        else:
            explanation_parts.append("I suggested a clearer word choice to improve precision.")

    # Level-specific simplification
    if level == 'Beginner':
        explanation_parts.append("I'll keep it simple: try writing short sentences and practicing common verbs.")
    elif level == 'Intermediate':
        explanation_parts.append("Try variations of this sentence in different tenses to build flexibility.")
    else:
        explanation_parts.append("Consider stylistic tweaks and register for more natural tone.")

    explanation = ' '.join(explanation_parts)
    learning_tip_options = {
        'Grammar': [
            "Practice irregular verbs and simple past forms.",
            "Focus on one tense at a time when you practice.",
        ],
        'Fluency': [
            "Read short dialogues and mimic rhythm and contractions.",
            "Record yourself and compare to native examples.",
        ],
        'Vocabulary': [
            "Learn one new synonym a day and use it in a sentence.",
            "Build word pairs (visit, went; purchase, buy) and use them.",
        ],
    }
    learning_tip = random.choice(learning_tip_options.get(mode.capitalize(), learning_tip_options['Grammar']))

    encouragement = random.choice(phrases['encouragement'])

    return {
        "corrected_sentence": corrected,
        "explanation": explanation,
        "natural_sentence": natural,
        "learning_tip": learning_tip,
        "encouragement": encouragement,
    }


def generate_mock_conversation_reply(conversation, level="Beginner", mode="Grammar"):
    """Produce a friendly, varied conversation reply in mock mode.

    Adds gentle corrections when needed, short explanations, and a natural follow-up question.
    Uses small random variations and level-specific phrasing.
    """
    # Find last user turn
    last_user = None
    for msg in reversed(conversation):
        if msg.get("role") == "user":
            last_user = msg.get("content", "")
            break

    if not last_user:
        starters = [
            "Hi there! How would you like to practice today?",
            "Hello! Ready for a quick practice?",
            "Hi — send a sentence and I'll give you feedback!",
        ]
        return random.choice(starters)

    # Friendly templates
    prefaces = {
        'Beginner': ["That's a great start.", "Good one!"],
        'Intermediate': ["Nice attempt — let's refine it a bit.", "Good effort."],
        'Advanced': ["Good point — here are a few notes.", "Well observed."],
    }

    # Identify common issues and correct a single small item
    corrections = {
        'goed': 'went', 'i are': 'I am', "she dont": "she doesn't", 'dont': "don't", 'cant': "can't"
    }
    corrected = last_user
    corrected_flag = False
    found_pair = None
    for k, v in corrections.items():
        if re.search(rf"\b{k}\b", corrected, flags=re.IGNORECASE):
            corrected = re.sub(rf"\b{k}\b", v, corrected, flags=re.IGNORECASE)
            corrected_flag = True
            found_pair = (k, v)
            break

    # Choose a short reply depending on mode
    mode = (mode or 'Grammar').capitalize()
    if corrected_flag:
        reasons = {
            'goed': "correct past-tense of an irregular verb",
            'i are': "subject-verb agreement",
            'she dont': "verb form and contraction",
        }
        wrong, right = found_pair
        reason = reasons.get(wrong, 'a minor usage point')
        templates = [
            f"I made a tiny correction: '{right}'. I changed it because {reason}.",
            f"Small fix: use '{right}' ({reason}).",
            f"I adjusted a small grammar point: '{right}'.",
        ]
        core = random.choice(templates)
        follow = "Can you make another sentence using the corrected form?"
    else:
        flu_templates = [
            "That sounds natural — nice phrasing.",
            "Good sentence — try shortening it for fluency.",
            "Clear and simple — well done.",
        ]
        vocab_templates = [
            "Nice idea — consider a stronger verb here.",
            "Good choice — you could swap a word for a more precise one.",
            "Interesting phrasing — think about synonyms to vary tone.",
        ]
        if mode == 'Fluency':
            core = random.choice(flu_templates)
            follow = "Could you say that in an even shorter or more natural way?"
        elif mode == 'Vocabulary':
            core = random.choice(vocab_templates)
            follow = "Can you replace one word with a synonym and see how it changes the tone?"
        else:
            core = "That looks grammatically fine; good job."
            follow = "Can you try another sentence in the same tense?"

    # Level preface
    lev = (level or 'Beginner').capitalize()
    pre = random.choice(prefaces.get(lev, ['Good.']))

    assistant_reply = f"{pre} {core} {follow}"
    # ensure it ends with question if follow is present
    assistant_reply = assistant_reply.strip()
    if follow and not assistant_reply.endswith('?'):
        assistant_reply = assistant_reply + '?'

    return assistant_reply


def get_conversation_reply(conversation, level="Beginner", mode="Grammar"):
    """Return an assistant reply string for the current conversation.

    Uses OpenAI ChatCompletion when available; otherwise falls back to mock.
    The conversation is a list of {role, content} dicts.
    Mode influences whether the assistant focuses on grammar, fluency or vocabulary.
    """
    level = (level or "Beginner").capitalize()
    mode = (mode or "Grammar").capitalize()

    system_prompt = (
        "You are an experienced English linguistics professor who speaks like a friendly human teacher. "
        "When engaging in a conversation, give short, helpful replies, gently correct errors, and ask follow-up questions to encourage practice. "
        f"Adjust the detail level for the student's level ({level}) and focus on {mode} practice."
    )

    if USE_MOCK_AI:
        # Simple mock that uses the last user message and returns a teaching-style reply
        reply = generate_mock_conversation_reply(conversation, level, mode=mode)
        return reply, "(mock)"

    # Build OpenAI messages from the stored conversation
    messages = [{"role": "system", "content": system_prompt}]
    for msg in conversation:
        messages.append({"role": msg.get("role", "user"), "content": msg.get("content", "")})

    try:
        resp = openai.ChatCompletion.create(
            model=DEFAULT_MODEL,
            messages=messages,
            temperature=0.6,
            max_tokens=300,
        )
        content = resp["choices"][0]["message"]["content"].strip()
        return content, content
    except Exception as e:
        # On error, return fallback message
        return (
            "Sorry, I couldn't reach the AI service. Try again later or enable mock mode.",
            str(e),
        )


def compute_mistake_metric(original, corrected):
    """Simple metric: return 0 if corrected equals original (ignoring trailing punctuation and case), else 1."""
    if not original or not corrected:
        return 0
    def norm(s):
        return s.strip().lower().rstrip('.!?,')
    return 0 if norm(original) == norm(corrected) else 1


# ---- Progress helpers (session-backed, lightweight) ----

def get_suggested_topic(level="Beginner", mode="Grammar", explanation=""):
    """Return a short suggested topic string based on level and mode and optionally explanation hints."""
    level = (level or "Beginner").capitalize()
    mode = (mode or "Grammar").capitalize()

    # Keyword hints from explanation
    expl = (explanation or "").lower()
    if "tense" in expl or "past" in expl or "went" in expl:
        return "Irregular verbs & past tense practice"
    if "agreement" in expl or "subject-verb" in expl:
        return "Subject-verb agreement exercises"
    if "word" in expl or "vocab" in expl or "synonym" in expl:
        return "Synonyms & vocabulary building"

    # Fallback mapping by mode & level
    if mode == "Grammar":
        if level == "Beginner":
            return "Irregular verbs & simple past"
        elif level == "Intermediate":
            return "Verb tenses & agreement"
        else:
            return "Complex tense usage & clause structure"
    elif mode == "Fluency":
        if level == "Beginner":
            return "Short dialogue practice & linking words"
        elif level == "Intermediate":
            return "Contractions & natural phrasing"
        else:
            return "Register and natural sentence rhythm"
    else:  # Vocabulary
        if level == "Beginner":
            return "Common synonyms for everyday verbs"
        elif level == "Intermediate":
            return "Collocations and nuance"
        else:
            return "Advanced vocabulary & tone"


def infer_mistake_tags(original, corrected, explanation=""):
    """Return a list of simple tags inferred from the explanation or differences."""
    tags = []
    expl = (explanation or "").lower()
    if "tense" in expl or any(w in expl for w in ["went","went to","past"]):
        tags.append("verb_tense")
    if "agree" in expl or "subject-verb" in expl:
        tags.append("subject_verb_agreement")
    if "word" in expl or "vocab" in expl or "synonym" in expl:
        tags.append("vocabulary")
    if not tags and original and corrected:
        # simple fallback: if words changed, mark as 'correction'
        if original.strip().lower() != corrected.strip().lower():
            tags.append("general_correction")
    return tags


def update_session_progress(original, corrected, explanation, level, mode, suggested_topic, session_obj):
    """Update session-backed simple progress counters and return a short progress note."""
    # Initialize structures
    session_obj.setdefault("attempts", 0)
    session_obj.setdefault("mistake_counts", {})
    session_obj.setdefault("strengths", [])

    session_obj["attempts"] += 1

    # Infer tags
    tags = infer_mistake_tags(original, corrected, explanation)
    for t in tags:
        session_obj["mistake_counts"][t] = session_obj["mistake_counts"].get(t, 0) + 1

    # Update strengths heuristically
    # If no mistakes (corrected == original), mark accuracy
    if compute_mistake_metric(original, corrected) == 0:
        if "accuracy" not in session_obj["strengths"]:
            session_obj["strengths"].append("accuracy")
    else:
        # If correction involved vocabulary, mark vocabulary practice as a strength target
        if "vocabulary" in tags and "vocabulary" not in session_obj["strengths"]:
            session_obj["strengths"].append("vocabulary")

    # Save suggested topic and a short progress note
    session_obj["suggested_topic"] = suggested_topic

    # Create a concise progress note
    if compute_mistake_metric(original, corrected) == 0:
        note = f"Great job — this sentence is accurate. Next: {suggested_topic}."
    else:
        primary = tags[0] if tags else "general practice"
        # human-friendly label
        label_map = {
            "verb_tense": "verb tenses",
            "subject_verb_agreement": "subject-verb agreement",
            "vocabulary": "vocabulary",
            "general_correction": "general corrections",
        }
        human_label = label_map.get(primary, primary.replace('_', ' '))
        note = f"You're improving in {human_label}; next practice: {suggested_topic}."

    session_obj["last_progress_note"] = note
    # Return the note for immediate display
    return note


def generate_recommendation(level="Beginner", mode="Grammar", explanation=""):
    """Return a short, personalized recommendation dict: concept, challenge, motivation.

    Uses the level and mode and (optionally) the explanation text to tailor a compact
    next-step suggestion that feels actionable and encouraging.
    """
    level = (level or "Beginner").capitalize()
    mode = (mode or "Grammar").capitalize()
    expl = (explanation or "").lower()

    # Heuristic rules based on explanation content
    if "past" in expl or "went" in expl or "goed" in expl:
        concept = "Irregular past tense"
        challenge = "Write three sentences using irregular past verbs (e.g., go→went)."
        motivation = "Mastering past tense helps you tell stories more clearly."
        return {"concept": concept, "challenge": challenge, "motivation": motivation}

    if "agreement" in expl or "subject-verb" in expl or "i are" in expl:
        concept = "Subject-verb agreement"
        challenge = "Make five sentences focusing on proper subject-verb pairs."
        motivation = "Small drills reinforce correct patterns quickly."
        return {"concept": concept, "challenge": challenge, "motivation": motivation}

    # Mode + level defaults
    if mode == "Grammar":
        if level == "Beginner":
            concept = "Simple past & irregular verbs"
            challenge = "Correct and write 3 short past-tense sentences."
            motivation = "Short focused practice builds confidence."
        elif level == "Intermediate":
            concept = "Verb tenses & agreement"
            challenge = "Rewrite a short paragraph in a different tense."
            motivation = "Shifting tenses boosts flexibility in expression."
        else:
            concept = "Complex tense usage"
            challenge = "Compare two sentences in different tenses and note nuance."
            motivation = "Deeper awareness improves precision."
    elif mode == "Fluency":
        if level == "Beginner":
            concept = "Linking words & short dialogues"
            challenge = "Speak or write a 4-line dialogue using simple connectors."
            motivation = "Practicing small dialogues builds natural rhythm."
        elif level == "Intermediate":
            concept = "Contractions & natural phrasing"
            challenge = "Record a short sentence using contractions, then repeat it faster."
            motivation = "Rhythm and contractions make speech more fluent."
        else:
            concept = "Register and sentence rhythm"
            challenge = "Rewrite a sentence at formal and informal registers."
            motivation = "Tone awareness helps you adapt to different contexts."
    else:  # Vocabulary
        if level == "Beginner":
            concept = "Common synonyms"
            challenge = "Replace one verb in five sentences with a synonym."
            motivation = "A few new words increase your expressive power."
        elif level == "Intermediate":
            concept = "Collocations & nuance"
            challenge = "Find collocates for 'make' or 'do' and use them in sentences."
            motivation = "Collocations give your language more native-like quality."
        else:
            concept = "Advanced vocabulary & tone"
            challenge = "Write three sentences using higher-register vocabulary."
            motivation = "Precision of vocabulary elevates your writing and speaking."

    return {"concept": concept, "challenge": challenge, "motivation": motivation}


def get_ai_feedback(text, level="Beginner", mode="Grammar"):
    # Adjust guidance based on learning level
    level = (level or "Beginner").capitalize()
    mode = (mode or "Grammar").capitalize()

    system_base = "You are an experienced English linguistics professor. Be kind, encouraging, and educational."

    if level == "Beginner":
        level_guidance = (
            "Explain very simply. Use basic grammar terms, short sentences, and one clear example. "
            "Focus on the single most important correction and a tiny practice tip."
        )
    elif level == "Intermediate":
        level_guidance = (
            "Provide a clearer correction, mention common intermediate mistakes, and give one short example sentence. "
            "Explain why the original was off and give a short suggestion for practice."
        )
    else:  # Advanced
        level_guidance = (
            "Give a deeper linguistic explanation (word choice, register, tone, collocation, fluency). "
            "Include stylistic suggestions and brief examples contrasting the original and a polished version."
        )

    # Mode-specific instruction
    if mode == "Grammar":
        mode_guidance = "Focus on sentence structure, tense errors, and subject-verb agreement."
    elif mode == "Fluency":
        mode_guidance = "Focus on natural expression, smoothness, linking words, and rhythm."
    else:  # Vocabulary
        mode_guidance = "Focus on synonyms, stronger word choices, and collocations."

    system_prompt = f"{system_base} {level_guidance} {mode_guidance}"

    user_prompt = (
        "Analyze the student sentence and return ONLY a JSON object with keys: "
        "corrected_sentence, explanation, natural_sentence, learning_tip, encouragement. "
        "Make the explanation match the student's level (Beginner/Intermediate/Advanced). "
        "Tailor the feedback to the requested mode (Grammar/Fluency/Vocabulary). "
        "Do not include any extra text outside the JSON.\n\n"
        f"Student sentence: {text}\nLevel: {level}\nMode: {mode}"
    )

    # If configured to use mock AI (no API key), generate a local mock response
    if USE_MOCK_AI:
        mock = generate_mock_feedback(text, level, mode)
        return mock, "(mock)"

    try:
        resp = openai.ChatCompletion.create(
            model=DEFAULT_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
            max_tokens=400,
        )

        content = resp["choices"][0]["message"]["content"].strip()

        # Attempt to extract a JSON object from the response robustly
        def _extract_json_from_text(text):
            if not text:
                return None
            # Try direct parse first
            try:
                return json.loads(text)
            except Exception:
                pass
            # Strip common fence characters
            s = text.strip().strip('`')
            # Find the first balanced JSON object by scanning braces
            start = s.find("{")
            if start == -1:
                return None
            depth = 0
            for i in range(start, len(s)):
                if s[i] == '{':
                    depth += 1
                elif s[i] == '}':
                    depth -= 1
                    if depth == 0:
                        candidate = s[start:i+1]
                        try:
                            return json.loads(candidate)
                        except Exception:
                            return None
            return None

        data = _extract_json_from_text(content)
        if data:
            return data, content
        else:
            # If parsing fails, return None so the template can show raw AI text
            return None, content

    except Exception as e:
        # On error, return a helpful fallback message
        fallback = {
            "corrected_sentence": "",
            "explanation": "Could not reach AI service. Please check the server logs or your OPENAI_API_KEY.",
            "natural_sentence": "",
            "learning_tip": "Make sure the OPENAI_API_KEY environment variable is set.",
            "encouragement": "Keep practicing — you'll improve quickly!",
        }
        return fallback, str(e)


@app.route("/", methods=["GET", "POST"])
def home():
    feedback = None
    raw_response = ""
    user_text = ""

    # Prepare conversation and mode state
    conversation = session.get("conversation", [])
    conversation_mode = session.get("conversation_mode", False)

    if request.method == "POST":
        # reset conversation request
        if request.form.get("reset_conversation"):
            session.pop("conversation", None)
            session["conversation_mode"] = False
            return render_template(
                "index.html",
                feedback=None,
                raw_response="",
                user_text="",
                level=request.form.get("level", "Beginner"),
                mock_mode=USE_MOCK_AI,
                conversation=[],
                conversation_mode=False,
            )

        # Determine mode and store it in session
        conversation_mode = bool(request.form.get("conversation"))
        session["conversation_mode"] = conversation_mode

        user_text = request.form.get("user_input", "")
        level = request.form.get("level", "Beginner")
        practice_mode = request.form.get("practice_mode", session.get("practice_mode", "Grammar"))
        session["practice_mode"] = practice_mode

        if conversation_mode:
            # Add user's message to conversation and get assistant reply
            conversation = session.get("conversation", [])
            conversation.append({"role": "user", "content": user_text})
            session["conversation"] = conversation

            assistant_reply, raw = get_conversation_reply(conversation, level=level, mode=practice_mode)
            conversation.append({"role": "assistant", "content": assistant_reply})
            session["conversation"] = conversation

            # Update basic session progress for conversation interactions
            # We do a lightweight update: increment attempts and suggest a topic
            suggested = get_suggested_topic(level=level, mode=practice_mode, explanation="")
            session.setdefault('attempts', 0)
            session['attempts'] = session.get('attempts', 0) + 1
            session['suggested_topic'] = suggested
            session['last_progress_note'] = f"Practice conversational {practice_mode.lower()} — next: {suggested}."

            # Keep conversation for rendering
            return render_template(
                "index.html",
                feedback=None,
                raw_response=raw,
                user_text="",
                level=level,
                practice_mode=practice_mode,
                mock_mode=USE_MOCK_AI,
                conversation=conversation,
                conversation_mode=True,
                celebrate=False,
                reinforcement_msg=None,
                streak=session.get('streak', 0),
                progress_note=session.get('last_progress_note'),
                suggested_topic=session.get('suggested_topic'),
            )
        else:
            # Single-sentence feedback mode (existing behavior)
            feedback, raw_response = get_ai_feedback(user_text, level=level, mode=practice_mode)

            # Positive reinforcement logic (compare to previous attempt)
            celebrate = False
            reinforcement_msg = None
            streak = session.get('streak', 0)

            try:
                corrected = feedback.get('corrected_sentence', '') if isinstance(feedback, dict) else ''
                explanation = feedback.get('explanation', '') if isinstance(feedback, dict) else ''
            except Exception:
                corrected = ''
                explanation = ''

            new_count = compute_mistake_metric(user_text, corrected)
            prev_count = session.get('last_mistake_count')

            # Determine improvement
            if prev_count is not None:
                if new_count < prev_count:
                    celebrate = True
                    streak = streak + 1
                    session['streak'] = streak
                    reinforcement_msg = f"Great improvement! {streak} practice win(s) in a row — keep it up!"
                else:
                    # gentle encouragement when mistakes remain or same
                    streak = 0
                    session['streak'] = streak
                    if new_count > prev_count:
                        reinforcement_msg = "Good effort — keep practicing and you'll see steady progress."
                    else:
                        reinforcement_msg = "Nice try — a small tweak next time will help."
            else:
                # First attempt: gentle praise if correct, else encouragement
                if new_count == 0:
                    celebrate = True
                    streak = 1
                    session['streak'] = streak
                    reinforcement_msg = "Excellent! That sentence looks good — well done."
                else:
                    session['streak'] = 0
                    reinforcement_msg = "Keep going — small steps lead to real progress."

            # Save current metric for next comparison
            session['last_mistake_count'] = new_count

            # Suggested topic and progress note (works with mock or real responses)
            suggested = get_suggested_topic(level=level, mode=practice_mode, explanation=explanation)
            progress_note = update_session_progress(user_text, corrected, explanation, level, practice_mode, suggested, session)

            # Generate a short guided recommendation (concept / challenge / motivation)
            recommendation = generate_recommendation(level=level, mode=practice_mode, explanation=explanation)
            # store recommendation in session for persistence across requests
            session['last_recommendation'] = recommendation

            # make these available to the template
            request._reinforce = {
                'celebrate': celebrate,
                'reinforcement_msg': reinforcement_msg,
                'streak': streak,
                'progress_note': progress_note,
                'suggested_topic': suggested,
                'recommendation': recommendation,
            }

    # preserve selected level and practice mode in the form
    level = request.form.get("level", "Beginner") if request.method == "POST" else "Beginner"
    practice_mode = request.form.get("practice_mode", session.get("practice_mode", "Grammar")) if request.method == "POST" else session.get("practice_mode", "Grammar")
    conversation = session.get("conversation", [])
    conversation_mode = session.get("conversation_mode", False)

    # Extract reinforcement info if set during the request
    reinforce = getattr(request, '_reinforce', None) or {}
    celebrate = reinforce.get('celebrate', False)
    reinforcement_msg = reinforce.get('reinforcement_msg', None)
    streak = reinforce.get('streak', session.get('streak', 0))

    # Progress & recommendation info
    progress_note = reinforce.get('progress_note', session.get('last_progress_note'))
    suggested_topic = reinforce.get('suggested_topic', session.get('suggested_topic'))
    recommendation = reinforce.get('recommendation', session.get('last_recommendation'))

    return render_template(
        "index.html",
        feedback=feedback,
        raw_response=raw_response,
        user_text=user_text,
        level=level,
        practice_mode=practice_mode,
        mock_mode=USE_MOCK_AI,
        conversation=conversation,
        conversation_mode=conversation_mode,
        celebrate=celebrate,
        reinforcement_msg=reinforcement_msg,
        streak=streak,
        progress_note=progress_note,
        suggested_topic=suggested_topic,
        recommendation=recommendation,
    )


if __name__ == "__main__":
    app.run(debug=True)
