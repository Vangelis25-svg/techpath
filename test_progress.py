
from ai.progress_tools import get_learning_progress

progress = get_learning_progress()

print("TECHPATH LEARNING PROGRESS")
print("=" * 35)

for key, value in progress.items():
    print(f"{key}: {value}")
