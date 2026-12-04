"""
**Genetration Step**: The idea in 4 steps
- Retrieve. You already have this: retrieve(question) gives you 5 chunks.
- Build the context. Turn the chunks into one numbered text block:
[1] T. Rowe Price (TROW), filed 2025-08-01: Net revenues in Q2 2025 were ...
[2] T. Rowe Price (TROW), filed 2024-07-26: ...
- Ask the model. Send the System_prompt + the context + the user_question to gpt-4o-mini.
- Collect the sources. Find which [n] numbers appear in the answer, and map them back to the chunks to get the URLs.
"""

from app import config
from app.retrieval import retrieve
import re                          # to find [1], [2] in the answer
from openai import OpenAI


_openai = OpenAI(api_key=config.OPENAI_API_KEY)

NOT_FOUND = "I can't find this in the press releases."

# The rules for the model (f-string, so NOT_FOUND is filled in)
SYSTEM_PROMPT = f"""You answer questions about company earnings press releases.
Rules:
1. Use ONLY the numbered sources below. Do not use outside knowledge.
2. Cite every fact with its source number in square brackets, e.g. [1] or [2][3].
3. Each source shows its company and filing date. If the question asks about a specific
   company or period, use only sources that clearly match it, and say which release a number comes from.
4. If the sources don't contain the answer, reply exactly with: {NOT_FOUND}
5. Keep the answer short. Copy numbers exactly as they appear in the sources.
6. Take units (millions, billions, %) only from the source, never guess or add one.
   Tables are flattened into plain text, so several unit labels (e.g. "in millions" and "in billions")
   can be mixed together. If you can't tell which unit belongs to a number, give the number and say the unit is unclear."""


def build_context(hits):
    """Turn the chunks into one numbered text block."""
    blocks = []                                          # one text block per chunk
    for i, hit in enumerate(hits, start=1):              # number the chunks 1, 2, 3, ...
        header = f"[{i}] {hit['company']} ({hit['ticker']}), filed {hit['date']}:"
        blocks.append(f"{header}\n{hit['text']}")        # header line + chunk text
    return "\n\n".join(blocks)                           # blank line between blocks


def ask_model(question, context):
    """Send SYSTEM_PROMPT + context + question to gpt-4o-mini. return as text"""
    response = _openai.chat.completions.create(
        model=config.CHAT_MODEL,
        temperature=0,             # 0 = no randomness: same question -> same answer, sticks to the sources
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Sources:\n\n{context}\n\nQuestion: {question}"},   # sources first, then the question
        ],
    )
    return response.choices[0].message.content



def cited_sources(answer_text, hits):
    """Return only the hits the answer actually cites."""
    numbers = re.findall(r"\[(\d+)\]", answer_text)      # e.g. ["1", "3", "1"]
    numbers = sorted(set(int(n) for n in numbers))       # ints, no duplicates, sorted -> [1, 3]

    sources = []
    for n in numbers:
        if 1 <= n <= len(hits):                          # skip numbers that don't exist, e.g. [7] with 5 hits
            hit = hits[n - 1]                            # [1] is hits[0], so subtract 1
            sources.append({
                "number": n,                             # the [n] used in the answer
                "ticker": hit["ticker"],
                "company": hit["company"],
                "date": hit["date"],
                "url": hit["url"],
            })
    return sources

def answer(question, k=5, ticker=None):
    """Full pipeline: retrieve -> context -> model -> sources."""
    hits = retrieve(question, k=k, ticker=ticker)        # 1. top-k chunks
    if not hits:                                         # nothing found (e.g. unknown ticker)
        return {"answer": NOT_FOUND, "sources": []}

    context = build_context(hits)                        # 2. numbered text block
    answer_text = ask_model(question, context)           # 3. ask the model
    sources = cited_sources(answer_text, hits)           # 4. map [n] back to the chunks

    return {"answer": answer_text, "sources": sources}

if __name__ == "__main__":
    import sys
    question = " ".join(sys.argv[1:]) or "What were BlackRock's net inflows?"
    result = answer(question)
    print(result["answer"])
    print("\nSources:")
    for s in result["sources"]:
        print(f"- {s['ticker']} {s['date']}  {s['url']}")