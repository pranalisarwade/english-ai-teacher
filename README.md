# AI English Practice Agent

A lightweight Flask web app that acts as an AI English teacher.

Features
- Single-sentence feedback (corrected sentence, explanation, natural sentence, tip, encouragement)
- Conversation practice mode with short teacher replies
- Learning levels: Beginner, Intermediate, Advanced
- Practice modes: Grammar, Fluency, Vocabulary
- Session-backed progress tracking (attempts, strengths, common mistakes)
- Mock mode for offline demos (no API key needed)

Requirements
- Python 3.8+
- See `requirements.txt` for Python package dependencies

Environment
- Copy `.env.example` → `.env` and set your `OPENAI_API_KEY` to enable real AI
- The app uses `python-dotenv` (optional). If no key is present, mock mode is used automatically.

Run locally
1. (Optional) Create and activate a virtualenv
2. pip install -r requirements.txt
3. Copy `.env.example` to `.env` and add your `OPENAI_API_KEY` (do not commit `.env`)
4. python3 app.py
5. Open http://127.0.0.1:5000/

Run with Docker
1. Build: docker build -t english-agent .
2. Run (pass env): docker run --rm -p 5000:5000 --env-file .env english-agent

Security note
- Never commit your API key. Use `.env` and ensure `.gitignore` excludes it.

Screenshots
- (Add screenshots of Student Input, Professor Feedback, and Next Step panels here)

License & notes
- This is a demo educational app; adapt the prompts and logic responsibly when using real API keys.
