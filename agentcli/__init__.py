"""Calls coding agent CLIs and reads what they did. What each CLI is, is in config.json.

Standard library only; it depends on nothing else of this repository, so that the folder can be
used on its own.
"""

from .calls import call
from .commands import command, entries, entry
from .logs import events_of, final_answer, question_texts, read_log, read_transcript, wrote_plan
from .process import AGENTS, environment, home_of, kill, run_process
