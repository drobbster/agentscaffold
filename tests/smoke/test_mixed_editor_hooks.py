"""Smoke: generated mixed-editor hooks answer JSON and index once.

Uses a disposable project, isolated HOME/state, and a fake skills CLI so the
developer's install and editor settings stay untouched.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from agentscaffold.hooks.config import EnforcementConfig, HookRuleConfig
from agentscaffold.hooks.events import HookEvent
from agentscaffold.hooks.generators.claude_code import write_claude_code_hooks
from agentscaffold.hooks.generators.cursor import INDEX_HOOK_REL_PATH, write_cursor_hooks
from agentscaffold.hooks.worker import INDEX_LAST_SUCCESS, project_state

pytestmark = pytest.mark.smoke


def _env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    import shutil

    source_home = Path(os.environ.get("HOME", str(Path.home())))
    home = tmp_path / "home"
    state = tmp_path / "xdg-state"
    scaffold_home = tmp_path / "agentscaffold-home"
    home.mkdir()
    state.mkdir()
    scaffold_home.mkdir()
    extensions = source_home / ".duckdb" / "extensions"
    if extensions.is_dir():
        shutil.copytree(extensions, home / ".duckdb" / "extensions")
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("XDG_STATE_HOME", str(state))
    monkeypatch.setenv("AGENTSCAFFOLD_HOME", str(scaffold_home))
    monkeypatch.delenv("SCAFFOLD_HOOK_DISABLE", raising=False)
    return dict(os.environ)


def _project(root: Path) -> Path:
    root.mkdir(parents=True)
    (root / "scaffold.yaml").write_text(
        "agents:\n  agents_md: false\n"
        "enforcement:\n"
        "  freshness_trigger: true\n"
        "  auto_orient: true\n"
        "  rules:\n"
        "    - event: SessionStart\n"
        "      command: scaffold orient\n"
        "    - event: PostToolUse\n"
        "      matcher: Edit|Write|NotebookEdit\n"
        "      command: scaffold index --incremental\n"
        "    - event: PostToolUse\n"
        "      matcher: Edit|Write|NotebookEdit\n"
        "      command: scaffold agents skills --if-standards-changed\n"
    )
    (root / "src").mkdir()
    (root / "src" / "app.py").write_text("def smoke_symbol():\n    return 1\n")
    (root / "docs" / "ai" / "standards").mkdir(parents=True)
    (root / ".scaffold").mkdir()
    (root / ".scaffold" / ".skills_generated").write_text("")
    return root.resolve()


def _config() -> EnforcementConfig:
    return EnforcementConfig(
        freshness_trigger=True,
        auto_orient=True,
        rules=[
            HookRuleConfig(event=HookEvent.SESSION_START, command="scaffold orient"),
            HookRuleConfig(
                event=HookEvent.POST_TOOL_USE,
                matcher="Edit|Write|NotebookEdit",
                command="scaffold index --incremental",
            ),
            HookRuleConfig(
                event=HookEvent.POST_TOOL_USE,
                matcher="Edit|Write|NotebookEdit",
                command="scaffold agents skills --if-standards-changed",
            ),
        ],
    )


def _run_hook(
    command: str, payload: dict, *, cwd: Path, env: dict[str, str]
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        shell=True,  # noqa: S602 - run the generated editor command as written
        input=json.dumps(payload),
        cwd=str(cwd),
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )


def test_generated_mixed_editor_hooks_are_json_safe_and_stable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    env = _env(tmp_path, monkeypatch)
    project = _project(tmp_path / "project")
    hook_command = f"{sys.executable} -m agentscaffold.hooks.router"
    write_cursor_hooks(_config(), project, hook_command=hook_command)
    write_claude_code_hooks(_config(), project, hook_command=hook_command)
    first_settings = (project / ".claude" / "settings.json").read_text()
    first_cursor = (project / ".cursor" / "hooks.json").read_text()
    write_cursor_hooks(_config(), project, hook_command=hook_command)
    write_claude_code_hooks(_config(), project, hook_command=hook_command)
    assert (project / ".claude" / "settings.json").read_text() == first_settings
    assert (project / ".cursor" / "hooks.json").read_text() == first_cursor

    settings = json.loads(first_settings)
    post = [entry["hooks"][0]["command"] for entry in settings["hooks"]["PostToolUse"]]
    start = [entry["hooks"][0]["command"] for entry in settings["hooks"]["SessionStart"]]
    assert post.count(f"./{INDEX_HOOK_REL_PATH}") == 1
    assert "scaffold index --incremental" not in post
    assert start == ["./.cursor/hooks/scaffold-session.sh"]
    skills_cmd = next(command for command in post if command != f"./{INDEX_HOOK_REL_PATH}")
    session_cmd = start[0]

    cursor_payload = {"file_path": str(project / "src" / "app.py")}
    claude_payload = {
        "tool_input": {"file_path": str(project / "src" / "app.py")},
        "cwd": str(project),
    }
    shim = f"./{INDEX_HOOK_REL_PATH}"
    cursor_result = _run_hook(shim, cursor_payload, cwd=project, env=env)
    claude_result = _run_hook(shim, claude_payload, cwd=project, env=env)
    skills_result = _run_hook(skills_cmd, claude_payload, cwd=project, env=env)
    session_claude = _run_hook(
        session_cmd, {"cwd": str(project), "hook_event_name": "SessionStart"}, cwd=project, env=env
    )
    session_cursor = _run_hook(
        session_cmd,
        {
            "session_id": "smoke-session",
            "hook_event_name": "sessionStart",
            "workspace_roots": [str(project)],
        },
        cwd=project,
        env=env,
    )

    for result in (
        cursor_result,
        claude_result,
        skills_result,
        session_claude,
        session_cursor,
    ):
        json.loads(result.stdout)
        assert result.returncode == 0
    for result in (cursor_result, claude_result, skills_result):
        assert result.stdout.strip() == "{}"
    for result in (session_claude, session_cursor):
        payload = json.loads(result.stdout)
        assert isinstance(payload, dict)
    assert skills_result.returncode == 0

    state_dir, _ = project_state(project)
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline and not (state_dir / INDEX_LAST_SUCCESS).is_file():
        time.sleep(0.2)
    assert (state_dir / INDEX_LAST_SUCCESS).is_file()


def test_standalone_cursor_shim_still_returns_json(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    env = _env(tmp_path, monkeypatch)
    project = _project(tmp_path / "cursor-only")
    hook_command = f"{sys.executable} -m agentscaffold.hooks.router"
    write_cursor_hooks(_config(), project, hook_command=hook_command)
    result = _run_hook(
        f"./{INDEX_HOOK_REL_PATH}",
        {"file_path": str(project / "src" / "app.py")},
        cwd=project,
        env=env,
    )
    assert json.loads(result.stdout) == {}
    assert result.returncode == 0
