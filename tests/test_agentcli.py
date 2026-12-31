"""The CLI library. No model is used: each CLI is a fake that answers in its format."""

import json
import sys
import textwrap
import unittest

from support import CLIS, assert_dies, temporary_folder

import agentcli

CLAUDE = ["claude", "-p", "P", "--model", "M", "--output-format", "stream-json", "--verbose"]
NO_WEB = ["--disallowedTools", "WebSearch,WebFetch"]


class Commands(unittest.TestCase):
    """The arguments each use gives each CLI."""

    def test_evals(self):
        self.assertEqual(agentcli.command("claude", "P", "M", "eval"), CLAUDE + [
            "--setting-sources", "project", "--strict-mcp-config", "--permission-mode", "acceptEdits",
            "--allowedTools", "Bash", "Read", "Write", "Edit", "Glob", "Grep", "Skill"])
        self.assertEqual(agentcli.command("codex", "P", "M", "eval"), [
            "codex", "exec", "--json", "--skip-git-repo-check", "--sandbox", "workspace-write", "--add-dir", ".git",
            "-m", "M", "P"])
        self.assertEqual(agentcli.command("agy", "P", "M", "eval"), [
            "agy", "-p", "P", "--model", "M", "--output-format", "stream-json", "--dangerously-skip-permissions",
            "--sandbox"])

    def test_effort_only_where_the_entry_takes_it(self):
        self.assertEqual(agentcli.command("claude", "P", "M", "eval", effort="low")[-2:], ["--effort", "low"])
        for cli in ("codex", "agy"):
            self.assertEqual(agentcli.command(cli, "P", "M", "eval", effort="low"),
                             agentcli.command(cli, "P", "M", "eval"))

    def test_benchmark(self):
        full = CLAUDE + NO_WEB + ["--dangerously-skip-permissions"]
        self.assertEqual(agentcli.command("claude", "P", "M", "full"), full)
        self.assertEqual(agentcli.command("claude", "P", "M", "full", continued=True), full + ["--continue"])
        self.assertEqual(agentcli.command("codex", "P", "M", "full"), [
            "codex", "exec", "--json", "--dangerously-bypass-approvals-and-sandbox", "--skip-git-repo-check",
            "--web-search", "disabled", "-m", "M", "P"])
        self.assertEqual(agentcli.command("agy", "P", "M", "full"), [
            "agy", "-p", "P", "--model", "M", "--output-format", "stream-json", "--dangerously-skip-permissions"])

    def test_plan_mode_is_claude_only(self):
        self.assertEqual(agentcli.command("claude", "P", "M", "plan"), CLAUDE + NO_WEB + ["--permission-mode", "plan"])
        for cli in ("codex", "agy"):
            self.assertNotIn("plan", agentcli.entry(cli)["permissions"])


def lines(*events):
    return "\n".join(json.dumps(e) for e in events) + "\n"


def codex_item(**item):
    return {"type": "event_msg", "payload": {"type": "item_completed", "item": item}}


def codex_command(command, output=""):
    return codex_item(type="CommandExecution", command=["/bin/bash", "-lc", command], aggregated_output=output)


def agy_calls(*calls):
    return {"type": "PLANNER_RESPONSE", "tool_calls": [{"name": n, "args": a} for n, a in calls]}


# What a run of each CLI leaves, cut to what is read: the output, then the session files by id.
RUNS = {
    "codex": (
        [{"type": "thread.started", "thread_id": "top"},
         {"type": "item.completed", "item": {"type": "agent_message", "text": "done"}}],
        {"top": [codex_command("echo probe-ok", "probe-ok\n"),
                 codex_item(type="SubAgentActivity", kind="started", agent_thread_id="child"),
                 codex_item(type="FileChange", changes={".es/config.env": {"type": "add", "content": "x"}}),
                 codex_item(type="AgentMessage", questions=[{"title": "Which color?", "options": ["red"]}])],
         "child": [codex_command("echo probe-sub", "probe-sub\n")]}),
    "agy": (
        [{"event": "init", "conversation_id": "top"},
         {"event": "step_update", "step_update": {"state": "DONE", "step_type": "subagent",
                                                  "subagent_info": {"subagents": [{"conversation_id": "child"}]}}},
         {"event": "result", "result": {"status": "SUCCESS", "response": "done\n"}}],
        {"top": [agy_calls(("run_command", {"CommandLine": '"echo probe-ok"'})),
                 {"type": "GENERIC", "content": "probe-ok\n"},
                 agy_calls(("edit_file", {"Path": '".es/config.env"'}),
                           ("ask_question", {"questions": '[{"question": "Which color?"}]'}))],
         "child": [agy_calls(("run_command", {"CommandLine": '"echo probe-sub"'})),
                   {"type": "GENERIC", "content": "probe-sub\n"}]}),
}


def recorded_run(name, home, leave_out=()):
    """The output of a run of that CLI, with its session files written under home."""
    output, sessions = RUNS[name]
    pattern = agentcli.entry(name)["session"]["files"]
    for identifier, events in sessions.items():
        if identifier not in leave_out:
            path = home / pattern.replace("*", "x").format(id=identifier)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(lines(*events))
    return lines(*output) + '{"type": "half'


class Readers(unittest.TestCase):
    def setUp(self):
        self.home = temporary_folder(self)

    def read(self, name, **options):
        return agentcli.read_log(recorded_run(name, self.home, **options), agentcli.entry(name), self.home)

    def of(self, log, kind):
        return [(a["agent"], a["text"]) for a in log["actions"] if a["kind"] == kind]

    def test_a_line_cut_in_half_is_ignored(self):
        call = {"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "Bash", "input": {"command": "ls"}}]}}
        result = {"type": "result", "result": "done"}
        text = lines(call, result) + 'not an event\n{"type":"res'
        self.assertEqual(list(agentcli.events_of(text)), [call, result])
        self.assertEqual(agentcli.read_transcript(text, "claude"), (["ls"], result))

    def test_each_cli_gives_its_commands_and_answer(self):
        claude = ('{"type":"assistant","message":{"content":[{"type":"tool_use","name":"Bash","input":'
                  '{"command":"echo probe-ok","description":"Print"}}]},"parent_tool_use_id":null}\n'
                  '{"type":"result","subtype":"success","is_error":false,"result":"done","num_turns":2}\n')
        log = agentcli.read_log(claude + '{"type": "half', agentcli.entry("claude"))
        self.assertEqual((self.of(log, "command"), log["answer"], log["error"]), ([("main", "echo probe-ok")], "done", ""))
        for name in RUNS:
            with self.subTest(name):
                log = self.read(name)
                self.assertIn(("main", "echo probe-ok"), self.of(log, "command"))
                self.assertEqual((log["answer"].strip(), log["error"]), ("done", ""))

    def test_the_final_answer_of_each_cli(self):
        events = {"claude": [{"type": "result", "result": "Done."}],
                  "codex": [{"type": "item.completed", "item": {"type": "agent_message", "text": "First."}},
                            {"type": "item.completed", "item": {"type": "agent_message", "text": "Done."}}],
                  "agy": [{"event": "result", "result": {"response": "Done."}}]}
        for cli in CLIS:
            self.assertEqual(agentcli.final_answer(cli, events[cli]), "Done.", cli)
            self.assertEqual(agentcli.final_answer(cli, []), "", cli)

    def test_the_session_files_give_the_subagents_and_the_questions(self):
        for name in RUNS:
            with self.subTest(name):
                log = self.read(name)
                self.assertEqual(self.of(log, "command"), [("main", "echo probe-ok"), ("child", "echo probe-sub")])
                self.assertEqual([text.strip() for _, text in self.of(log, "output")], ["probe-ok", "probe-sub"])
                self.assertEqual(self.of(log, "write"), [("main", ".es/config.env")])
                self.assertIn("Which color?", self.of(log, "question")[0][1])
                self.assertLessEqual({"command", "output", "write", "question", "agent", "background", "read"},
                                     set(log["reads"]))

    def test_a_missing_session_file_is_not_read(self):
        for name in RUNS:
            for gone in ("top", "child"):
                with self.subTest(name, gone=gone):
                    self.home = self.home / name / gone
                    log = self.read(name, leave_out=(gone,))
                    self.assertFalse({"command", "output", "write", "question", "agent"} & set(log["reads"]))
                    self.assertIn("answer", log["reads"])

    def test_a_launch_in_the_background_is_read_from_its_entry(self):
        line = ('{"type":"user","message":{"content":[{"type":"tool_result","content":[{"type":"text",'
                '"text":"%s"}]}]}}')
        for text, found in (("Async agent launched successfully.", 1), ("probe-sub", 0)):
            log = agentcli.read_log(line % text, agentcli.entry("claude"))
            self.assertEqual(len([a for a in log["actions"] if a["kind"] == "background"]), found)

    def test_a_subagent_the_turn_did_not_wait_for_is_a_launch_in_the_background(self):
        aborted = {"type": "event_msg", "payload": {"type": "turn_aborted", "reason": "interrupted", "duration_ms": 850}}
        # A forked subagent inherits its parent's history, with a turn marked aborted and no duration.
        inherited = {"type": "event_msg", "payload": {"type": "turn_aborted", "reason": "interrupted"}}
        for left, found in ((True, ["850"]), (False, [])):
            home = self.home / str(left)
            output = recorded_run("codex", home)
            child = next(home.rglob("*-child.jsonl"))
            child.write_text(child.read_text() + lines(inherited, *([aborted] if left else [])))
            log = agentcli.read_log(output, agentcli.entry("codex"), home)
            self.assertEqual([a["text"] for a in log["actions"] if a["kind"] == "background"], found)


# A fake CLI: the request says what it does, and it answers in the format of the CLI it plays.
FAKE = textwrap.dedent('''
    import json, subprocess, sys, time
    from pathlib import Path

    cli, request, model, permission = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]

    def say(**event):
        print(json.dumps(event), flush=True)

    if request == "ask":
        said = f"Which color? ({model} {' '.join(permission)})"
        say(type="assistant", message={"content": [{"type": "tool_use", "name": "AskUserQuestion",
                                                    "input": {"questions": [{"question": "Which color?"}]}}]})
        say(type="result", result=said)
    elif request == "slow":
        child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"], start_new_session=True)
        Path("child").write_text(str(child.pid))
        time.sleep(60)
    else:  # fail with the message given
        if cli == "claude":
            say(type="result", is_error=True, result=request)
        elif cli == "codex":
            say(type="turn.failed", error={"message": request})
        else:
            print(request, file=sys.stderr)
        sys.exit(1)
''')


class Call(unittest.TestCase):
    def setUp(self):
        self.folder = temporary_folder(self)
        (self.folder / "fake.py").write_text(FAKE)

    def call(self, cli, request, limit=20):
        fake = {**agentcli.entry(cli), "command": [sys.executable, str(self.folder / "fake.py"), cli, "{prompt}",
                                                   "{model}", "{permission}"]}
        return agentcli.call(fake, request, "M", "eval", cwd=self.folder, limit=limit)

    def test_an_answer_with_a_question_is_finished(self):
        result = self.call("claude", "ask")
        self.assertEqual((result["status"], result["questions"], result["error"]), ("finished", ["Which color?"], ""))
        self.assertTrue(result["answer"].startswith("Which color? (M --setting-sources project "), result["answer"])
        self.assertEqual([a["kind"] for a in result["actions"]], ["question"])

    def test_an_error_keeps_the_original_message(self):
        for cli in CLIS:
            with self.subTest(cli):
                result = self.call(cli, "not signed in")
                self.assertEqual((result["status"], result["error"]), ("error", "not signed in"))

    def test_the_usage_limit_message_of_a_cli_that_documents_one(self):
        for cli, message in (("claude", "You've hit your session limit · resets 3:45pm"),
                             ("claude", "You've hit your weekly limit · resets Mon 12am"),
                             ("codex", "You’ve hit your usage limit. Try again at 3:00 PM."),
                             ("codex", "Quota exceeded. Check your plan and billing details.")):
            with self.subTest(message):
                result = self.call(cli, message)
                self.assertEqual((result["status"], result["error"]), ("usage limit", message))

    def test_a_cli_with_no_documented_limit_message_gives_an_error_with_the_message(self):
        result = self.call("agy", "Resource exhausted: quota")
        self.assertEqual((result["status"], result["error"]), ("error", "Resource exhausted: quota"))

    def test_a_call_over_the_limit_is_cut_with_what_it_opened(self):
        result = self.call("claude", "slow", limit=2)
        self.assertEqual(result["status"], "cut off")
        assert_dies(self, int((self.folder / "child").read_text()))

    def test_a_command_that_is_not_there_is_an_error(self):
        result = agentcli.call({**agentcli.entry("agy"), "command": [str(self.folder / "none")]}, "P", "M", "eval")
        self.assertEqual(result["status"], "error")
        self.assertIn("none", result["error"])


if __name__ == "__main__":
    unittest.main()
