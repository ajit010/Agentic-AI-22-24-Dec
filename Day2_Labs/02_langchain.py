"""Lab 11. Python chooses the tool. LangChain formats the update."""
import argparse
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableLambda
from langchain_core.tools import tool
from langchain_google_genai import ChatGoogleGenerativeAI

from ticket_tools import get_ticket_status

lookup = tool(get_ticket_status)
prompt = ChatPromptTemplate.from_messages([
    ("system", "Write one sentence for the {audience}. Include the ID and status. "
               "For an engineer include service and priority. For a manager use plain "
               "language without technical details. Use only the record. "
               "Do not infer current health, impact or cause."),
    ("human", "{record}"),
])


def offline_reply(formatted):
    """Use the formatted messages and real tool data, without a network call."""
    instructions, human = formatted.to_messages()
    row = json.loads(human.content)
    if "for the manager" in instructions.content:
        return f"Ticket {row['ticket_id']} is {row['status'].lower()}."
    return f"{row['ticket_id']} is {row['status']} ({row['priority']}) for {row['application']}."


def choose_model(live):
    if not live:
        return RunnableLambda(offline_reply)
    load_dotenv(Path(__file__).with_name(".env"))
    key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
    if not key:
        raise SystemExit("Missing key. Configure .env or omit --live.")
    return ChatGoogleGenerativeAI(
        model=os.getenv("GEMINI_MODEL") or "gemini-3.1-flash-lite",
        api_key=key, vertexai=False, max_retries=0, timeout=45)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ticket", default="T-1024")
    parser.add_argument("--audience", choices=["engineer", "manager"], default="engineer")
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    row = lookup.invoke({"ticket_id": args.ticket})
    print("TOOL", row)
    if "error" in row:
        print("STOP", row["error"])
        return
    print("MODE", "live Gemini" if args.live else "offline template")
    values = {"audience": args.audience, "record": json.dumps({"ticket_id": args.ticket, **row})}
    model = choose_model(args.live)
    chain = prompt | model | StrOutputParser()
    print("PROMPT", prompt.invoke(values).to_string())
    try:
        print("ANSWER", chain.invoke(values))
    except Exception as exc:
        raise SystemExit(f"Stopped: {type(exc).__name__}. Check model, access and quota.") from None


if __name__ == "__main__":
    main()
