# Contributing

Thanks for helping. Questions are welcome in the issues or in our Telegram group
[DevHarbor](https://t.me/+t1qJ_32133FjNjNk) (Drones & Aviation topic).

## Adding a check, step by step

You don't need a drone or a real log: tests build small synthetic `.bin` files.

1. **Pick an issue** and comment "I'd like to take this" so two people don't do the same one.
2. **Fork and clone**, then set up:
   ```bash
   git clone https://github.com/<your-username>/flightlog-doctor
   cd flightlog-doctor
   python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
   pip install -e ".[dev]"
   python -m pytest -q
   ```
3. **Write the check** in `flightlog/checks/<name>.py`, using `vibration.py` as the template:
   - `NAME`: shown in the report
   - `NEEDS`: the message types it reads, so the reader skips everything else
   - `check(log) -> Result`: `log.get("BAT")` gives a list of dicts, each with a `t` (seconds)
   - return `SKIP` when the log doesn't have the data, never crash
   Then add the module to `ALL` in `flightlog/checks/__init__.py`.
4. **Base thresholds on the ArduPilot (or PX4) docs** and put the link in the module docstring
   and in `docs=`. If you use your own judgement, say so in a comment.
5. **Test it** in `tests/test_<name>.py`: at least one clean case, one warn/problem case and one
   "message missing" case. `tests/dataflash.py` can write a real `.bin` if you want to test the
   reader end to end.
6. **Open a pull request** that says which issue it closes (`Closes #3`).

## Rules of thumb

- Plain language in `summary` and `cause`: someone who just crashed should understand it.
- "Usually caused by", never certainty. A log shows symptoms.
- No new dependencies without discussing it in the issue first.
- Never commit real logs: they contain a home location. Synthetic data only.
- Code, comments and messages are in English.
