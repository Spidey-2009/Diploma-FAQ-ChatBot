from groq import Groq

client = Groq(
    api_key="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"
)

response = client.chat.completions.create(
    model="llama-3.3-70b-versatile",
    messages=[
        {
            "role": "user",
            "content": "What is POLYCET?"
        }
    ]
)

print(response.choices[0].message.content)