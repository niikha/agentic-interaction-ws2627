import argparse
import os

from .llmconnection import MODEL, run_agent_loop
from .logger import Event, Logger

CONDITIONS = ("direct", "preview")


def main() -> str:
    condition = os.environ.get("CONDITION", "").strip().lower()

    # Validate before argparse so a missing/empty CONDITION is always reported,
    # even when the positional argument is also missing.
    if condition not in CONDITIONS:
        got = "not set" if not condition else f"got: {condition!r}"
        return f"CONDITION must be set to one of:\n {', '.join(CONDITIONS)} \n({got})."

    run_logger = Logger(condition, MODEL)

    try:
        parser = argparse.ArgumentParser()

        #Get arument and log beginning of the run

        parser.add_argument("value")
        args = parser.parse_args()

        run_logger.log_event(Event.USER_TASK, args={"message": args.value})

        #call OpenAI API with request

        content = run_agent_loop(args.value, run_logger, condition)

        run_logger.log_event(Event.FINAL, args={"message": content})
        return content
    
    except Exception as error:
        run_logger.log_event(
            Event.ERROR,
            tool="main",
            args={
                "exception_type": type(error).__name__,
                "exception": str(error),
            },
            ok=False,
        )
        return f"An error occurred while running the agent: \n\n{error}\n\n" \
        "For more details see " + run_logger.get_log_file_name()


if __name__ == "__main__":
    print(main())
