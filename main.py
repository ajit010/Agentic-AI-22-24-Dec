## Connection with GitHub MCP Server

import asyncio
import os

from dotenv import load_dotenv
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
from google import genai

load_dotenv()

URL = "https://api.githubcopilot.com/mcp/readonly"

headers = {
    "Authorization": f"Bearer {os.getenv('GITHUB_TOKEN')}"
}

gemini_api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")

client = genai.Client(
    api_key=gemini_api_key
)


def extract_text(result):
    parts = []
    for item in getattr(result, "content", []) or []:
        text = getattr(item, "text", None)
        if text:
            parts.append(text)

    if parts:
        return "\n".join(parts)

    structured = getattr(result, "structuredContent", None)
    if isinstance(structured, dict):
        for key in ("text", "content"):
            value = structured.get(key)
            if isinstance(value, str):
                return value

    return ""


async def main():
    github_owner = os.getenv("GITHUB_OWNER")
    github_repo = os.getenv("GITHUB_REPO")
    github_path = os.getenv("GITHUB_PATH", "hr_policy.md")
    gemini_model = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")

    missing = [
        name for name, value in (
            ("GITHUB_TOKEN", os.getenv("GITHUB_TOKEN")),
            ("GITHUB_OWNER", github_owner),
            ("GITHUB_REPO", github_repo),
            ("GEMINI_API_KEY/GOOGLE_API_KEY", gemini_api_key),
        ) if not value
    ]
    if missing:
        raise SystemExit(
            "Missing environment variables: " + ", ".join(missing)
        )

    # Connect to GitHub MCP server
    async with streamablehttp_client(
        URL, headers=headers
    ) as (read, write, _):

        async with ClientSession(read, write) as session:

            # Initialize connection
            await session.initialize()
            print("MCP Server Connected Successfully!")

            # Discover available tools
            tools = await session.list_tools()

            print("\nAvailable Tools:")
            for tool in tools.tools:
                print(tool.name)


            while True:

                question = input("\nAsk your question: ")

                if question.lower() == "exit":
                    break

                # Retrieve document from GitHub
                result = await session.call_tool(
                    "get_file_contents",
                    arguments={
                        "owner": github_owner,
                        "repo": github_repo,
                        "path": github_path,
                    },
                )

                if getattr(result, "isError", False):
                    print("GitHub MCP error:", extract_text(result) or "Unable to retrieve file")
                    continue

                repository_context = extract_text(result)
                if not repository_context:
                    print(f"Could not read {github_path} from {github_owner}/{github_repo}")
                    continue

                prompt = (
                    "Answer the user's question using only the repository context below. "
                    "If the answer is not present, say that it is not specified in the repository.\n\n"
                    f"Repository context ({github_owner}/{github_repo}/{github_path}):\n"
                    f"{repository_context}\n\n"
                    f"User question:\n{question}"
                )

                try:
                    response = client.models.generate_content(
                        model=gemini_model,
                        contents=prompt,
                        config={"max_output_tokens": 1000},
                    )
                    print("\nResponse:")
                    print(response.text or "No response generated.")
                except Exception as error:
                    print(f"\nGemini error: {type(error).__name__}: {error}")

asyncio.run(main())

