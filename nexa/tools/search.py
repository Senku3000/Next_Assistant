from datetime import date

from langchain_community.tools.tavily_search import TavilySearchResults
from langchain_core.tools import tool

from nexa.config import TAVILY_API_KEY
from nexa.llm import generation_llm, review_llm

# Stores the chain-of-thought log from the last search call
_last_cot_log: list[dict] = []


def get_last_cot_log() -> list[dict]:
    """Return the chain-of-thought log from the most recent search."""
    return list(_last_cot_log)


@tool
def search_net(query: str) -> str:
    """Search the web for information and return a verified summary.

    Uses a chain-of-thought review mechanism: a generator LLM summarizes
    search results, then a reviewer LLM validates accuracy. Up to 3
    revision rounds ensure the summary is factual and well-structured.
    """
    global _last_cot_log
    _last_cot_log = []
    today = date.today().strftime("%B %d, %Y")

    search_tool = TavilySearchResults(
        tavily_api_key=TAVILY_API_KEY,
        max_results=3,
        k=5,
    )
    search_results = search_tool.invoke(query)

    # Log: sources found
    sources = [r.get("title", r.get("url", "")) for r in search_results if isinstance(r, dict)]
    _last_cot_log.append({
        "role": "system",
        "text": f"Found {len(search_results)} sources: {', '.join(s[:50] for s in sources[:3])}",
    })

    context = f"Today's date: {today}\nQuery: {query}\nSearch Results:\n{search_results}"

    summary = ""
    for attempt in range(3):
        # Step 1: Generator LLM creates summary
        summary_prompt = f"""You are an expert web researcher. Today's date is {today}.
Answer the query using ONLY the search results below. 2-3 sentences max.

STRICT RULES:
- COPY-PASTE exact numbers, prices, and percentages directly from the search results text
- NEVER calculate, derive, or estimate numbers yourself
- If the search results say "23,151.10" then write exactly "23,151.10"
- If you cannot find the exact answer in the results, say so

{context}"""
        summary = generation_llm.invoke(summary_prompt).content.strip()

        _last_cot_log.append({
            "role": "generator",
            "text": summary,
        })

        # Step 2: Reviewer LLM validates — keep it SHORT
        review_prompt = f"""You are a fact-checker. Today is {today}.

Search results: {search_results}

Summary to check: {summary}

Check: Do ALL numbers in the summary appear word-for-word in the search results? If the summary has a number that was calculated or estimated instead of copied from the results, REJECT it.

Reply in ONE line only:
- "APPROVED" if every number matches the search results exactly
- "REVISE: The correct value is [copy exact number from search results]"

No explanations. One line only."""
        review = review_llm.invoke(review_prompt).content.strip()

        _last_cot_log.append({
            "role": "reviewer",
            "text": review,
        })

        if review.startswith("APPROVED"):
            return summary

        feedback = review.replace("REVISE:", "").strip()
        context += f"\nReviewer Feedback (fix these errors): {feedback}"

    return summary
