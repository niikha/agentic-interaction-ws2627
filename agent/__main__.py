import argparse
import os
from typing import Any, Optional

from .context import Context, ContextData
from .llmconnection import MODEL, run_agent_loop
from .logger import Event, Logger

CONDITIONS = ("direct", "preview")


def get_task() -> tuple[Optional[str], bool]:
    """Return the task (None when triggered) and whether --trigger was used."""
    parser = argparse.ArgumentParser(prog="python -m agent")
    parser.add_argument("value", nargs="?", help="The task for the agent.")
    parser.add_argument(
        "--trigger",
        action="store_true",
        help="Start the agent with the context's signals as the task.",
    )
    args = parser.parse_args()

    if args.trigger and args.value is not None:
        parser.error("pass either a task or --trigger, not both")
    if args.trigger:
        return None, True
    if args.value is None:
        parser.error("a task or --trigger is required")
    return args.value, False


# Each check returns (skip, message): whether a triggered run should end without
# calling the model, and the message for the user (empty if not skipped).


def check_quiet_hours(context: ContextData) -> tuple[bool, str]:
    """Triggered runs must not disturb the user during quiet hours."""
    if not context.is_quiet_time():
        return False, ""
    quiet = context.quiet_hours
    return True, (
        f"Run skipped: it is {context.now.strftime('%H:%M')}, which is within "
        f"the quiet hours ({quiet.start.strftime('%H:%M')} to "
        f"{quiet.end.strftime('%H:%M')})."
    )


def check_no_signals(context: ContextData) -> tuple[bool, str]:
    """Without signals there is nothing to act on."""
    if context.signals:
        return False, ""
    return True, "Run skipped: the context contains no signals."


def run_task(
    task: str,
    context: ContextData,
    run_logger: Logger,
    condition: str,
    start_event: Event,
    log_args: Optional[dict[str, Any]] = None,
) -> str:
    """Run one agent loop for a task. Logs start_event with the task and a final
    event with the result; log_args is added to both."""
    log_args = log_args or {}

    run_logger.log_event(start_event, args={"message": task, **log_args})

    #call OpenAI API with request

    content = run_agent_loop(task, context, run_logger, condition)

    run_logger.log_event(Event.FINAL, args={"message": content, **log_args})
    return content


def main() -> str:
    condition = os.environ.get("CONDITION", "").strip().lower()

    # Validate before argparse so a missing/empty CONDITION is always reported,
    # even when the positional argument is also missing.
    if condition not in CONDITIONS:
        got = "not set" if not condition else f"got: {condition!r}"
        return f"CONDITION must be set to one of:\n {', '.join(CONDITIONS)} \n({got})."

    run_logger = Logger(condition, MODEL)

    try:
        #Get task and log beginning of the run

        task, triggered = get_task()

        context = Context.fetch()
        run_logger.log_event(Event.CONTEXT, args=context.to_json())

        if not triggered:
            return run_task(task, context, run_logger, condition, Event.USER_TASK)

        skip, content = check_quiet_hours(context)
        if skip:
            run_logger.log_event(
                Event.FINAL, args={"message": content, "skipped": "quiet_hours"}
            )
            return content

        skip, content = check_no_signals(context)
        if skip:
            run_logger.log_event(
                Event.FINAL, args={"message": content, "skipped": "no_signals"}
            )
            return content

        # One agent loop per signal, one after the other.
        answers = []
        for signal_index, signal in enumerate(context.signals, start=1):
            task = (
                f"You have been activated for the following reason:\n"
                f"{signal.to_prompt()}\n"
                f"Using your tools, check if there is a feasible solution and act on it if yes."
                f"If you can't, briefly explain why not."
            )
            content = run_task(
                task,
                context,
                run_logger,
                condition,
                Event.TRIGGER_SIGNAL,
                {"signal_index": signal_index, "signal_type": signal.type},
            )
            answers.append(content)
        return "\n\n".join(answers)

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
