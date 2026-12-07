import os
from openai import OpenAI

def instruct(prompt: str) -> str:

    client = OpenAI(
        api_key="YOUR-API-KEY",
        base_url="https://api.deepseek.com",
    )
    
    try:
        response = client.chat.completions.create(
            model="deepseek-flash",
            messages=prompt,
            stream=False,
            # Enable thinking mode and set reasoning effort (optional)
            reasoning_effort="high",
            extra_body={"thinking": {"type": "enabled"}},
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"Request failed: {e}"