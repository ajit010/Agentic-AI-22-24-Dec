"""Lab 15. Inspect the server without an LLM."""
import argparse
import asyncio
import json
from connection import connect, read_tool


async def main(args):
    async with connect() as session:
        print("CONNECTED")
        if args.action == "list":
            for tool in (await session.list_tools()).tools:
                print("TOOL", tool.name, tool.description)
                print("SCHEMA", json.dumps(tool.inputSchema))
            for item in (await session.list_resources()).resources:
                print("RESOURCE", item.uri)
            for item in (await session.list_prompts()).prompts:
                print("PROMPT", item.name)
        elif args.action == "resource":
            reply = await session.read_resource("ops://runbooks/http-503")
            print(reply.contents[0].text)
        elif args.action == "prompt":
            reply = await session.get_prompt("incident_brief", {"ticket_id": args.ticket})
            print(reply.messages[0].content.text)
        else:
            calls = {
                "ticket": ("get_ticket_status", {"ticket_id": args.ticket}),
                "health": ("get_application_health", {"application_name": args.app}),
                "history": ("get_incident_history", {"application_name": args.app}),
            }
            name, params = calls[args.action]
            print("CALL", name, params)
            result = await read_tool(session, name, params)
            print("RESULT", json.dumps(result, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["list", "ticket", "health", "history", "resource", "prompt"])
    parser.add_argument("--ticket", default="T-1024")
    parser.add_argument("--app", default="payment-api")
    try:
        asyncio.run(main(parser.parse_args()))
    except Exception as err:
        raise SystemExit(f"STOP: {type(err).__name__}. Check server, dependencies and STDIO.") from None
