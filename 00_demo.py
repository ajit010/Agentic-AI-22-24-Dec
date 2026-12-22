## Demo to verify if Gemi API key is working or not

import os
from google import genai
from dotenv import load_dotenv

load_dotenv()

try:
    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

    response = client.models.generate_content(
        model="gemini-3.1-flash-lite",
        contents="What is OpenAI"
    )

    print("SUCCESS:", response.text)

except Exception as e:
    print("FAILED:", e)