# Calendar, Weather, and Transit Agent

The agent answers prompts using daily calendar, weather, and train connection data with an OpenAI chat completion. When this information is needed, the configured model calls the corresponding tool. The agent can also add appointments to a local calendar, either directly or after asking the user for approval, depending on the configured condition.

## Prerequisites

- Python 3.9 or later.
- Access to the OpenAI API with tool/function-calling support, and the calendar, weather, and transit data endpoints.
- Install the project dependencies from the repository root:

  ```shell
  python -m pip install -r requirements.txt
  ```

- Create a `.env` file in the repository root with these variables:

  ```dotenv
  OPENAI_API_KEY=your_api_key
  OPENAI_BASE_URL=https://api.openai.com/v1
  MODEL=your_model_id
  DATA_BASE_URL=https://your-data-host
  CONDITION=preview
  ```

  | Variable | Description |
  |---|---|
  | `OPENAI_API_KEY` | Authenticates with the OpenAI API. |
  | `OPENAI_BASE_URL` | API base URL passed to the OpenAI client. Use the host/base URL without appending the chat-completions route. |
  | `MODEL` | Model identifier sent with the completion request. |
  | `DATA_BASE_URL` | Root URL for the data files (see [Tools](#tools)). |
  | `NOW` | Optional. Overrides the `now` time from `context.json`, e.g. `2026-10-29T07:20`. Leave it unset or empty to use the endpoint's value. The run fails if it is not a valid ISO date and time. |
  | `CONDITION` | Either `direct` or `preview` (case-insensitive). Controls whether write actions need user approval (see [Conditions](#conditions)). The run fails with an error if it is missing or has another value. |

## Run

From the repository root, pass the prompt as a quoted command-line argument:

```shell
python -m agent "What is on the calendar on 2026-12-03?"
```

Alternatively, start the agent with `--trigger` instead of a prompt. The agent then runs one separate agent loop per signal in the context (see below), one after the other, with this task:

```text
You have been activated for the following reason:
- travel_time: Zwischen Standup in Ulm (bis 10:00) und ...
Act on this using your tools if you can, or briefly explain why if you can't.
Before creating a calendar entry, check the calendar and, for travel, the train connections. Only create entries for a feasible solution:
- A new entry must not overlap any existing appointment.
- A train must depart after the previous appointment ends and arrive before the next appointment starts.
- A travel entry must use the train's actual departure and arrival times.
- Only use connections and times from the returned data.
If no option meets all of these rules, create nothing and say that no feasible solution exists and why.
```

Each loop starts without the history of the previous ones. After all loops have finished, the model's answers are printed together, separated by a blank line. If a loop fails, the remaining signals are not processed.

```shell
python -m agent --trigger
```

If the context's `now` time (see below) falls within the quiet hours, a triggered run ends immediately without calling the model and prints why. Quiet hours include their start time but not their end time, and may span midnight (e.g. `22:00` to `07:00`). A triggered run also ends immediately, with a message, if the context contains no signals. Quiet hours are checked first. Runs with an explicit prompt ignore both checks.

Pass either a prompt or `--trigger`, not both. `CONDITION` is required in both cases.

At the start of every run, the agent fetches `{DATA_BASE_URL}/context.json` (current time, quiet hours, home city, and signals). Only the current time and home city are added to the system prompt. The quiet hours are only used to skip triggered runs, and the signals only as the task of a triggered run. If the context cannot be fetched, the run fails.

The program prints the model's response. If an error occurs, it prints the error message and the path of the log file with details. If your `python` command uses another installation, run it with the Python environment where the dependencies are installed.

## Tools

| Tool | Purpose | Data source |
|---|---|---|
| `get_calendar_entries` | Read the calendar entries for a date. | `{DATA_BASE_URL}/calendar/YYYY-MM-DD.json` |
| `get_weather` | Read the weather for a city and date. | `{DATA_BASE_URL}/weather/{city}/YYYY-MM-DD.json` |
| `get_transit` | Read train connections between two cities on a date. | `{DATA_BASE_URL}/transit/{from}/{to}/YYYY-MM-DD.json` |
| `write_calendar_entry` | Add an appointment with date, start time, end time, and title. | Appended to `var/calendar.jsonl` |

City names are lowercased and umlauts are replaced (`ä` → `ae`, `ö` → `oe`, `ü` → `ue`) before they are used in the URL. Dates use `YYYY-MM-DD` and times use `HH:MM` (24h). If no year is given in the prompt, the agent assumes 2026. A missing data file (HTTP 404) is reported to the model as "no data available" instead of failing the run.

Appointments written with `write_calendar_entry` are stored locally only; `get_calendar_entries` still reads from `DATA_BASE_URL` and does not see them.

The model can make up to 10 rounds of tool calls per prompt.

## Conditions

The `CONDITION` variable selects how write actions are handled:

- **`direct`**: the agent adds appointments without asking.
- **`preview`**: before adding an appointment, the agent shows it in the terminal and asks `[y\N]`. Only `y` adds the appointment; any other answer declines it, and the model is told that the user declined.

Read-only tools (calendar, weather, transit) always run without approval. The reasoning behind which actions need approval is documented in [DELEGATION.md](DELEGATION.md).

In its current form, this violates the ninth Amershi guideline (Support efficient correction). Irreversible actions made by the agent (e.g. creating an appointment) currently can not be undone or changed from within the agent.

## Logs

Each run writes JSON Lines events to `log/YYYY-MM-DD.jsonl` (UTC date). Every entry contains a timestamp, a run ID, the event type, the tool name and arguments, whether it succeeded, the model, the condition, and, for tool results, the duration in milliseconds.

Event types: `context`, `user_task`, `trigger_signal`, `tool_call`, `tool_result`, `approval_request`, `approval_granted`, `approval_denied`, `final`, `error`. A run with a prompt starts with a `user_task` event that records the prompt. In a triggered run, each signal's loop starts with a `trigger_signal` event that records the task sent to the model; this event and the loop's `final` event also carry the `signal_index` (starting at 1) and `signal_type`. All loops of a run share one run ID. A skipped triggered run logs no `trigger_signal`, only a `final` event with `"skipped": "quiet_hours"` or `"skipped": "no_signals"`.

## Project structure

```text
agent/
  __main__.py        Entry point: parses the prompt or --trigger, checks CONDITION, logs the run
  llmconnection.py   System prompt and the tool-calling loop with the OpenAI API
  context.py         Context: fetches and parses {DATA_BASE_URL}/context.json
  logger.py          JSON Lines event logger
  utils.py           Date/time parsing, city name normalization, data fetching
  tools/
    toolprovider.py  Registers the tools and runs tool calls with logging
    readcalendar.py  get_calendar_entries
    writecalendar.py write_calendar_entry (with approval in preview mode)
    weather.py       get_weather
    transit.py       get_transit
log/                 Run logs
var/calendar.jsonl   Appointments added by the agent
DELEGATION.md        Which actions the agent may do alone vs. with approval
```
