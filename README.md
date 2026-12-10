# Calendar, Weather, and Transit Agent

A command-line agent that answers questions about your calendar, the weather, train connections, and your notes, and can add appointments to your calendar.

## Setup

1. Install Python 3.9 or later.
2. Install the dependencies from the repository root:

   ```shell
   python -m pip install -r requirements.txt
   ```

3. Create a `.env` file in the repository root:

   ```dotenv
   OPENAI_API_KEY=your_api_key
   OPENAI_BASE_URL=https://api.openai.com/v1
   MODEL=your_model_id
   DATA_BASE_URL=https://your-data-host
   CONDITION=preview
   ```

   | Variable | Description |
   |---|---|
   | `OPENAI_API_KEY` | Your OpenAI API key. |
   | `OPENAI_BASE_URL` | Base URL of the OpenAI-compatible API, without the chat-completions route. |
   | `MODEL` | The model to use. It must support tool calling. |
   | `DATA_BASE_URL` | Base URL of the host that provides the context, calendar, weather, transit, and notes data. |
   | `CONDITION` | `direct` or `preview`. Decides whether the agent asks before adding appointments (see [Approval](#approval)). Required. |
   | `NOW` | Optional. Overrides the current time, e.g. `2026-10-29T07:20`. |

## Usage

Run the agent from the repository root, using the Python environment where you installed the dependencies.

### Ask a question

Pass your request as a quoted argument:

```shell
python -m agent "What is on the calendar on 2026-12-03?"
python -m agent "Will it rain in Ulm tomorrow?"
python -m agent "Add a dentist appointment on 2026-12-10 from 14:00 to 15:00."
```

If you don't give a year, the agent assumes 2026.

### Let the agent act on its own

```shell
python -m agent --trigger
```

The agent checks the signals provided by the data host, such as a tight connection between two appointments, and works through them one at a time. For each one it looks for a solution, adds appointments if it finds one, or explains why it can't.

A triggered run does nothing if it is within your quiet hours, or if there are no signals.

Pass either a request or `--trigger`, not both.

## Approval

`CONDITION` decides how the agent adds appointments:

- **`direct`**: the agent adds appointments without asking.
- **`preview`**: the agent shows each appointment first and asks `[y\N]`. Only `y` adds it.

Reading the calendar, weather, train connections, and notes never needs approval. [DELEGATION.md](DELEGATION.md) explains which actions need approval and why.

## Limitations

- Appointments the agent adds are saved locally in `var/calendar.jsonl`. The agent does not see them when it reads your calendar.
- Appointments can't be undone or changed through the agent.
## Logs

Each run is logged to `log/YYYY-MM-DD.jsonl`. If an error occurs, the agent prints the error and the path of the log file.
