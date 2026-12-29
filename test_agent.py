
from ai.agent import run_agent

print("TECHPATH AI AGENT")
print("=" * 40)

question = input("Ask TechPath something: ")

print("\nThinking...\n")

answer = run_agent(question)

print("TECHPATH AI MENTOR:")
print(answer)
