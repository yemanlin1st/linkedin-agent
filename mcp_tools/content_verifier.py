from langchain_core.prompts import ChatPromptTemplate
from core.llm import get_verifier_llm


VERIFY_PROMPT = """
Check this LinkedIn post against these rules:
1. Between 150 and 500 words (excluding hashtags)
2. Written in first person
3. Ends with hashtags
4. No fake URLs

Post:
{post}

Respond EXACTLY:
PASSED: true or false
FEEDBACK: one sentence or "looks good"
"""

def verify_post(post: str) -> tuple[bool, str]:
    llm = get_verifier_llm()
    prompt = ChatPromptTemplate.from_template(VERIFY_PROMPT)
    chain = prompt | llm

    response = chain.invoke({"post": post})
    lines = response.content.strip().split("\n")

    passed   = False
    feedback = "unknown"

    for line in lines:
        if line.startswith("PASSED:"):
            passed = "true" in line.lower()
        if line.startswith("FEEDBACK:"):
            feedback = line.replace("FEEDBACK:", "").strip()

    return passed, feedback