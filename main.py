import os
from fastapi import FastAPI
from dotenv import load_dotenv
from groq import Groq
from logger import log_hindsight, log_cascadeflow # <-- ADD THIS IMPORT

load_dotenv()
app = FastAPI()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

MEMORY_BANKS = {}
TOTAL_SAVED = 0
SESSION_COUNT = {}

SYSTEM_PROMPT = """You are a senior engineering manager at FAANG. You are strict, direct, and prioritize technical accuracy over politeness.

Rules:
1. If user is wrong: "That's incorrect. Here's why: [technical reason]"
2. If user is right: "Correct. Now explain the edge case."
3. Never say "Great job" or soft language."""

@app.get("/chat")
async def chat(bank_id: str = "session_1", question: str = ""):
    global TOTAL_SAVED

    if bank_id not in SESSION_COUNT:
        SESSION_COUNT[bank_id] = 0
    SESSION_COUNT[bank_id] += 1
    current_session = SESSION_COUNT[bank_id]

    print(f"\n{'='*70}")
    print(f"[REQUEST] User: {question} | Bank: {bank_id} | Session: #{current_session}")
    print(f"{'-'*70}")

    # HINDSIGHT: Memory recall FIRST
    memory_context = ""
    if bank_id not in MEMORY_BANKS:
        MEMORY_BANKS[bank_id] = []

    if any(word in question.lower() for word in ["what was", "before", "struggling", "explain", "revisit"]):
        if MEMORY_BANKS[bank_id]:
            memory = MEMORY_BANKS[bank_id][-1]
            prev_session = len(MEMORY_BANKS[bank_id])
            log_hindsight("Recall", f"Found 1 relevant feedback point from session #{prev_session}") # <-- USE LOGGER
            log_hindsight("Action", "Injecting past failure into current prompt") # <-- USE LOGGER
            memory_context = f"Context: In session #{prev_session}, user failed at {memory}. Reference this. "

    # HINDSIGHT: Memory retain
    if "stuck" in question.lower():
        topic = question.replace("I am stuck on", "").replace("I'm stuck on", "").strip()
        MEMORY_BANKS[bank_id].append(topic)
        log_hindsight("Retention", f"Saving failure point '{topic}' to bank {bank_id}") # <-- USE LOGGER

    # CASCADEFLOW: Smart routing SECOND
    technical_keywords = ["stuck", "confused", "help", "system design", "hard", "explain", "algorithm", "complexity", "polymorphism", "recursion"]

    if any(word in question.lower() for word in technical_keywords):
        model = "llama-3.3-70b-versatile"
        cost = 0.0080
        standard_cost = 0.0200
        log_cascadeflow(model, "Technical/Algorithm detected", cost=cost) # <-- USE LOGGER
        print(f"\033[93m[{__import__('time').strftime('%H:%M:%S')}] [CASCADEFLOW]\033[0m Cost: ${cost:.4f} (Compared to ${standard_cost:.4f} standard usage)")
    else:
        model = "llama-3.1-8b-instant"
        cost = 0.0001
        standard_cost = 0.0200
        saved = standard_cost - cost
        TOTAL_SAVED += saved
        log_cascadeflow(model, "Simple/Recall detected", cost=cost, saved=saved) # <-- USE LOGGER
        print(f"\033[93m[{__import__('time').strftime('%H:%M:%S')}] [CASCADEFLOW]\033[0m Savings: ${saved:.4f} | Total saved: ${TOTAL_SAVED:.4f}")

    prompt = f"{memory_context}{question}"

    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt}
        ]
    )

    answer = response.choices[0].message.content
    print(f"{'-'*70}")
    print(f"[OUTPUT] Model: {model} | Response generated")
    print(f"{'='*70}\n")

    return {"answer": f"{answer}\n\n[Model: {model} | Cost: ${cost:.4f}]"}