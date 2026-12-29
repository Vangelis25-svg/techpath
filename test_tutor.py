
from ai.tutor import create_lesson, evaluate_answer


def display_lesson(lesson):
    print("\n" + "=" * 45)
    print("TECHPATH AI TUTOR")
    print("=" * 45)

    print("\nCONCEPT:")
    print(lesson["concept"])

    print("\nEXPLANATION:")
    print(lesson["explanation"])

    print("\nPRACTICAL EXAMPLE:")
    print(lesson["example"])

    print("\nPRACTICE QUESTION:")
    print(lesson["question"])


def main():

    print("=" * 45)
    print("       TECHPATH INTERACTIVE AI TUTOR")
    print("=" * 45)

    subject = input(
        "\nWhat subject would you like to study? "
    ).strip()

    topic = input(
        "What specific topic would you like to learn? "
    ).strip()

    if not subject or not topic:
        print("Please provide both a subject and a topic.")
        return

    full_topic = f"{subject}: {topic}"

    previous_concepts = []

    while True:

        print("\nPreparing your next lesson...")

        try:
            lesson = create_lesson(
                full_topic,
                previous_concepts
            )

        except RuntimeError as error:
            print("\nTutor error:")
            print(error)
            break

        display_lesson(lesson)

        while True:

            answer = input(
                "\nYour answer (or EXIT): "
            ).strip()

            if answer.lower() in ["exit", "quit", "stop"]:
                print("\nLearning session ended.")
                return

            if not answer:
                print("Please enter an answer.")
                continue

            print("\nEvaluating your answer...")

            try:
                evaluation = evaluate_answer(
                    lesson,
                    answer
                )

            except RuntimeError as error:
                print("\nEvaluation error:")
                print(error)
                return

            print("\nRESULT:")
            print(evaluation["result"])

            print("\nFEEDBACK:")
            print(evaluation["feedback"])

            print("\nEVIDENCE:")
            print(evaluation["evidence"])

            if evaluation["accepted"]:

                print("\n<escape>✓</escape> Your answer has been accepted!")

                previous_concepts.append(
                    lesson["concept"]
                )

                break

            print("\nHINT:")
            print(evaluation["hint"])

            print(
                "\nYour answer has not been accepted yet. "
                "Let's try again."
            )

        while True:

            command = input(
                "\nType NEXT for the next concept "
                "or EXIT to finish: "
            ).strip().lower()

            if command == "next":
                break

            if command in ["exit", "quit", "stop"]:
                print("\nLearning session ended.")
                return

            print(
                "You must type NEXT or EXIT. "
                "The next lesson is locked until then."
            )


if __name__ == "__main__":
    main()
