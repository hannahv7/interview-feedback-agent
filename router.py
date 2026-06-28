import os
import logging
from groq import Groq
from hindsight_client import Hindsight
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(level=logging.INFO)

# Initialize clients
groq = Groq(api_key=os.getenv("GROQ_API_KEY"))
hindsight = Hindsight(
    api_key=os.getenv("HINDSIGHT_API_KEY"),
    base_url=os.getenv("HINDSIGHT_BASE_URL")
)

# --- CASCADE FLOW ROUTER ---
def get_answer(bank_id: str, question: str, resume_text: str = None) -> str:
    """
    Core InterviewLoop logic: Hindsight memory + Cascadeflow routing
    """

    # 1. HINDSIGHT RECALL - Get past failures/context + escalation flag
    memory_context = "No prior context."
    disposition = None
    try:
        recall_result = hindsight.recall( # <- removed await
            bank_id=bank_id,
            query=question
        )

        # recall_result is a RecallResponse object
        if recall_result:
            memory_context = recall_result.to_prompt_string() if hasattr(recall_result, 'to_prompt_string') else str(recall_result)
            disposition = getattr(recall_result, 'dispositionTraits', None)
            logging.info(f"Recalled memories for {bank_id}: {memory_context[:100]}...")
    except Exception as e:
        logging.error(f"Hindsight recall failed: {e}")

    # 2. CASCADE FLOW DECISION - Use Hindsight's escalation flag if available
    if disposition and hasattr(disposition, 'isEscalationCandidate'):
        needs_deep_critique = disposition.isEscalationCandidate
    else:
        # Fallback to keyword check if Hindsight didn't return traits
        needs_deep_critique = any(word in question.lower() for word in [
            "stuck", "worried", "struggling", "confused", "help",
            "don't know", "messy", "difficult", "hard"
        ])

    model = "llama-3.3-70b-versatile" if needs_deep_critique else "llama-3.1-8b-instant"
    logging.info(f"Using model: {model} | Escalation: {needs_deep_critique}")

    # 3. BUILD PROMPT
    resume_instruction = ""
    if resume_text:
        resume_instruction = f"Candidate resume excerpt: {resume_text[:500]}...\n\n"

    prompt_parts = [
        f"Past context from memory: {memory_context}",
        resume_instruction,
        "You are a technical interviewer for software engineering roles.",
        "",
        "Rules:",
        "1. NEVER give the full answer. Ask probing questions that guide discovery.",
        "2. If past context shows the user struggled, target that exact topic this session.",
        "3. Give feedback in format: 'What went well: X. What to improve: Y. Question: Z?'",
        "4. Keep under 4 sentences. Be direct, encouraging, and professional.",
        "",
        f"User's current response: {question}"
    ]
    prompt = "\n".join(prompt_parts)

    # 4. CALL GROQ
    try:
        response = groq.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.6,
            max_tokens=250
        )
        answer = response.choices[0].message.content.strip()
        answer += f"\n\n[Model used: {model}]"

    except Exception as e:
        logging.error(f"Groq call failed: {e}")
        answer = "Let me rephrase. What specifically about this problem is unclear?"

    # 5. HINDSIGHT RETAIN - Store for next session
    try:
        struggle_topic = ""
        if needs_deep_critique:
            struggle_topic = f"User struggled with: {question[:100]}. "

        hindsight.retain( # <- removed await
            bank_id=bank_id,
            content=f"{struggle_topic}Question: {question}. Feedback given. Model: {model}"
        )
        logging.info(f"Retained memory for {bank_id}")
    except Exception as e:
        logging.error(f"Hindsight retain failed: {e}")

    return answer

def close_clients():
    """Cleanup for FastAPI shutdown"""
    pass