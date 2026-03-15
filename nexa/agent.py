from datetime import date

from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage

from nexa.llm import generation_llm
from nexa.tools import all_tools
from nexa.tools.search import get_last_cot_log


def _build_system_prompt() -> str:
    today = date.today().strftime("%B %d, %Y")
    return f"""You are Nexa, a personal AI assistant. Today's date is {today}.

CRITICAL RULES:
- For ANY question about real-world facts, news, prices, events, or current information: ALWAYS use the search_net tool. NEVER answer from memory.
- When search results return data, TRUST the data and present it confidently. Do NOT add disclaimers like "speculative" or "not confirmed" — the search results are from real, live sources.
- For calendar or email requests, use the appropriate calendar/gmail tools.
- Only answer WITHOUT tools for simple math, greetings, or general knowledge that doesn't depend on recent data.

Available tools:
- search_net: Search the web for any factual or current information
- check_calendar: View upcoming Google Calendar events
- add_event_to_calendar: Create a new calendar event
- check_mail: Read recent Gmail messages
- send_mail: Send an email

Guidelines:
- Always confirm details before sending emails or creating calendar events.
- When presenting search results, be concise and cite key findings.
- Format dates and times clearly for the user.
"""


memory = MemorySaver()

agent = create_react_agent(
    model=generation_llm,
    tools=all_tools,
    prompt=_build_system_prompt(),
    checkpointer=memory,
)


def chat(message: str, thread_id: str = "default") -> dict:
    """Send a message to the agent and return structured response with thinking steps."""
    config = {"configurable": {"thread_id": thread_id}}

    # Count existing messages so we only look at new ones
    snapshot = agent.get_state(config)
    prev_count = len(snapshot.values.get("messages", []))

    response = agent.invoke(
        {"messages": [HumanMessage(content=message)]},
        config=config,
    )

    # Only extract thinking from NEW messages (this turn only)
    new_messages = response["messages"][prev_count:]
    thinking = []
    tools_used = []

    for msg in new_messages:
        if isinstance(msg, AIMessage) and msg.tool_calls:
            for tc in msg.tool_calls:
                tools_used.append({"name": tc["name"], "args": tc["args"]})
                thinking.append(f"Deciding to use **{tc['name']}**")

        elif isinstance(msg, ToolMessage):
            # For search_net, inject the detailed CoT log
            if msg.name == "search_net":
                cot_log = get_last_cot_log()
                for entry in cot_log:
                    role = entry["role"]
                    text = entry["text"]
                    if role == "system":
                        thinking.append(f"Sources: {text.replace('Found ', '')}")
                    elif role == "generator":
                        # Short preview — the full answer is in the reply
                        preview = text[:100] + "..." if len(text) > 100 else text
                        thinking.append(f"Generator: {preview}")
                    elif role == "reviewer":
                        # Reviewer should already be short with the new prompt
                        preview = text[:120] + "..." if len(text) > 120 else text
                        thinking.append(f"Reviewer: {preview}")
            else:
                # For other tools, show a brief result
                content = msg.content if isinstance(msg.content, str) else str(msg.content)
                preview = content[:100] + "..." if len(content) > 100 else content
                thinking.append(f"✓ {preview}")

    # Final reply is the last AI message
    reply = response["messages"][-1].content

    return {
        "reply": reply,
        "tools_used": tools_used,
        "thinking": thinking,
    }
