
from ai.ollama_client import generate_response

print("Connecting to TechPath AI...")

try:
    answer = generate_response(
        prompt="Explain what an AI agent is in three simple sentences.",
        system="You are TechPath AI Mentor, a helpful technology tutor."
    )

    print("\nTechPath AI Mentor says:")
    print(answer)

except RuntimeError as error:
    print("\nConnection failed:")
    print(error)
