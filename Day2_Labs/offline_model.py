"""Script only the two model turns. ADK executes the actual Python tool."""
import re

from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_response import LlmResponse
from google.genai import types


class OfflineModel(BaseLlm):
    model: str = "offline-ticket-model"

    async def generate_content_async(self, llm_request, stream=False):
        messages = llm_request.contents
        ticket = re.search(r"T-[0-9]{4}", messages[0].parts[0].text).group()
        result = messages[-1].parts[0].function_response

        if result is None:
            part = types.Part.from_function_call(
                name="get_ticket_status", args={"ticket_id": ticket})
        else:
            record = result.response
            if "error" in record:
                answer = f"{ticket}: {record['error']}"
            else:
                answer = (f"{ticket} is {record['status']} "
                          f"({record['priority']}) for {record['application']}.")
            part = types.Part(text=answer)

        yield LlmResponse(content=types.Content(role="model", parts=[part]))
