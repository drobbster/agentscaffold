"""Tests for hook generators."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any

import pytest

from agentscaffold.hooks.config import EnforcementConfig, HookRuleConfig, PlatformHooksConfig
from agentscaffold.hooks.engine import HookEngine
from agentscaffold.hooks.events import HookEvent
from agentscaffold.hooks.generators.claude_code import (
    generate_claude_code_hooks,
    write_claude_code_hooks,
)
from agentscaffold.hooks.generators.cursor import (
    EMBED_COMMIT_HOOK_REL_PATHS,
    INDEX_HOOK_REL_PATH,
    CursorRuleClass,
    _build_frontmatter,
    generate_cursor_enforcement_files,
    generate_cursor_hooks_config,
    generate_enforcement_rule_file,
    is_router_shim,
    render_embedding_commit_hook_script,
    render_index_hook_script,
    write_cursor_hooks,
    write_embedding_commit_hooks,
)
from agentscaffold.hooks.generators.windsurf import (
    generate_windsurf_enforcement_section,
    write_windsurf_hooks,
)

_SESSION_ADAPTER = "./.cursor/hooks/scaffold-session.sh"

# ---------------------------------------------------------------------------
# B.2: Claude Code hook generator
# ---------------------------------------------------------------------------


def test_generate_claude_code_hooks_empty_config() -> None:
    cfg = EnforcementConfig(freshness_trigger=False, auto_orient=False)
    result = generate_claude_code_hooks(cfg, include_builtins=False)
    assert result == {"hooks": {}}


def test_generate_claude_code_hooks_builtins_freshness() -> None:
    cfg = EnforcementConfig(freshness_trigger=True, auto_orient=False)
    result = generate_claude_code_hooks(cfg, include_builtins=True)
    assert "PostToolUse" in result["hooks"]
    entries = result["hooks"]["PostToolUse"]
    commands = [e["hooks"][0]["command"] for e in entries]
    assert commands == ["./.cursor/hooks/scaffold-index.sh"]


def test_generate_claude_code_hooks_builtins_orient() -> None:
    cfg = EnforcementConfig(freshness_trigger=False, auto_orient=True)
    result = generate_claude_code_hooks(cfg, include_builtins=True)
    assert "SessionStart" in result["hooks"]
    assert result["hooks"]["SessionStart"][0]["hooks"][0]["command"] == _SESSION_ADAPTER


def test_generate_claude_code_hooks_user_rule() -> None:
    cfg = EnforcementConfig(
        freshness_trigger=False,
        auto_orient=False,
        rules=[
            HookRuleConfig(
                event=HookEvent.PRE_TOOL_USE,
                matcher="Edit",
                command="scaffold validate",
            )
        ],
    )
    result = generate_claude_code_hooks(cfg, include_builtins=False)
    assert "PreToolUse" in result["hooks"]
    entry = result["hooks"]["PreToolUse"][0]
    assert entry["matcher"] == "Edit"
    assert entry["hooks"][0]["command"] == "scaffold validate"


def test_generate_claude_code_hooks_non_tool_event_has_empty_matcher() -> None:
    cfg = EnforcementConfig(
        freshness_trigger=False,
        auto_orient=False,
        rules=[HookRuleConfig(event=HookEvent.SESSION_END, command="scaffold finalize")],
    )
    result = generate_claude_code_hooks(cfg, include_builtins=False)
    entry = result["hooks"]["SessionEnd"][0]
    assert entry["matcher"] == ""


def test_write_claude_code_hooks_creates_file(tmp_path: Path) -> None:
    cfg = EnforcementConfig()
    path = write_claude_code_hooks(cfg, tmp_path)
    assert path.exists()
    data = json.loads(path.read_text())
    assert "hooks" in data
    script = tmp_path / INDEX_HOOK_REL_PATH
    assert script.exists()
    assert script.stat().st_mode & 0o111


def test_write_claude_code_hooks_dry_run(tmp_path: Path) -> None:
    cfg = EnforcementConfig()
    path = write_claude_code_hooks(cfg, tmp_path, dry_run=True)
    assert not path.exists()


def test_write_claude_code_hooks_merges_existing(tmp_path: Path) -> None:
    cfg = EnforcementConfig()
    settings = tmp_path / ".claude" / "settings.json"
    settings.parent.mkdir(parents=True)
    settings.write_text(json.dumps({"model": "claude-opus-4-6"}))
    write_claude_code_hooks(cfg, tmp_path)
    data = json.loads(settings.read_text())
    assert "model" in data  # preserved
    assert "hooks" in data  # merged


def test_write_claude_code_hooks_validates_schema(tmp_path: Path) -> None:
    """Generated hooks must conform to Claude Code hook schema."""
    cfg = EnforcementConfig()
    write_claude_code_hooks(cfg, tmp_path)
    data = json.loads((tmp_path / ".claude" / "settings.json").read_text())
    hooks = data["hooks"]
    for event_name, entries in hooks.items():
        assert isinstance(event_name, str)
        for entry in entries:
            assert "matcher" in entry
            assert "hooks" in entry
            for h in entry["hooks"]:
                assert h["type"] == "command"
                assert isinstance(h["command"], str)


# ---------------------------------------------------------------------------
# B.3: Cursor rule taxonomy
# ---------------------------------------------------------------------------


def test_build_frontmatter_always() -> None:
    fm = _build_frontmatter(CursorRuleClass.ALWAYS)
    assert "alwaysApply: true" in fm
    assert fm.startswith("---")
    assert fm.count("---") == 2


def test_build_frontmatter_glob() -> None:
    fm = _build_frontmatter(CursorRuleClass.GLOB, globs=["src/**/*.py", "lib/**"])
    assert "alwaysApply: false" in fm
    assert "src/**/*.py" in fm


def test_build_frontmatter_agent_requested() -> None:
    fm = _build_frontmatter(CursorRuleClass.AGENT_REQUESTED, description="when editing API files")
    assert "alwaysApply: false" in fm
    assert "when editing API files" in fm


def test_generate_enforcement_rule_file_always() -> None:
    rule = HookRuleConfig(
        event=HookEvent.POST_TOOL_USE,
        matcher="Edit|Write",
        command="scaffold index --incremental",
        description="Keep graph fresh",
    )
    content = generate_enforcement_rule_file(rule, rule_class=CursorRuleClass.ALWAYS)
    assert "alwaysApply: true" in content
    assert "Keep graph fresh" in content
    assert "scaffold index --incremental" in content


def test_generate_cursor_enforcement_files_empty_rules(tmp_path: Path) -> None:
    cfg = EnforcementConfig()
    paths = generate_cursor_enforcement_files(cfg, output_dir=tmp_path)
    assert paths == []


def test_generate_cursor_enforcement_files_writes_files(tmp_path: Path) -> None:
    cfg = EnforcementConfig(
        rules=[
            HookRuleConfig(
                event=HookEvent.SESSION_START,
                command="scaffold orient",
                description="Auto-orient",
            )
        ]
    )
    paths = generate_cursor_enforcement_files(cfg, output_dir=tmp_path)
    assert len(paths) == 1
    assert paths[0].exists()
    content = paths[0].read_text()
    assert "alwaysApply: true" in content


def test_generate_cursor_enforcement_files_dry_run(tmp_path: Path) -> None:
    cfg = EnforcementConfig(
        rules=[HookRuleConfig(event=HookEvent.SESSION_START, command="scaffold orient")]
    )
    paths = generate_cursor_enforcement_files(cfg, output_dir=tmp_path, dry_run=True)
    assert len(paths) == 1
    assert not paths[0].exists()


def test_generate_cursor_enforcement_files_platform_disabled(tmp_path: Path) -> None:
    cfg = EnforcementConfig(
        rules=[HookRuleConfig(event=HookEvent.SESSION_START, command="x")],
        platforms={"cursor": PlatformHooksConfig(enabled=False)},
    )
    paths = generate_cursor_enforcement_files(cfg, output_dir=tmp_path)
    assert paths == []


# ---------------------------------------------------------------------------
# Native Cursor hooks (.cursor/hooks.json + afterFileEdit wrapper)
# ---------------------------------------------------------------------------


def test_generate_cursor_hooks_config_freshness() -> None:
    cfg = EnforcementConfig(freshness_trigger=True)
    payload = generate_cursor_hooks_config(cfg)
    assert payload["version"] == 1
    entries = payload["hooks"]["afterFileEdit"]
    assert entries[0]["command"] == f"./{INDEX_HOOK_REL_PATH}"


def test_generate_cursor_hooks_config_no_freshness() -> None:
    cfg = EnforcementConfig(freshness_trigger=False)
    payload = generate_cursor_hooks_config(cfg)
    assert payload["hooks"] == {}


def test_render_index_hook_script_is_a_router_shim() -> None:
    script = render_index_hook_script("/opt/venv/bin/scaffold-hook")
    assert script.startswith("#!/bin/sh")
    assert is_router_shim(script)
    # exec keeps the editor's stdin payload flowing to the router, which owns
    # locking, the state directory and the one-JSON-object reply.
    assert "exec /opt/venv/bin/scaffold-hook cursor-after-edit --scope project" in script
    assert "index --incremental" not in script
    assert "SCAFFOLD_HOOK_DISABLE" in script


def test_render_embedding_commit_hook_script_is_a_router_shim() -> None:
    script = render_embedding_commit_hook_script("scaffold hook")
    assert is_router_shim(script)
    assert "exec scaffold hook git-post-commit --scope project </dev/null" in script


def test_older_shell_hook_is_not_a_router_shim() -> None:
    assert not is_router_shim('#!/usr/bin/env bash\nscaffold_bin="scaffold"\n')


def test_write_embedding_commit_hooks_creates_executable_git_hooks(tmp_path: Path) -> None:
    paths = write_embedding_commit_hooks(tmp_path, hook_command="/tmp/scaffold-hook")
    assert [p.relative_to(tmp_path).as_posix() for p in paths] == list(EMBED_COMMIT_HOOK_REL_PATHS)
    for path in paths:
        assert path.exists()
        assert path.stat().st_mode & 0o111
        assert "exec /tmp/scaffold-hook git-post-commit" in path.read_text()


def test_write_cursor_hooks_creates_script_and_json(tmp_path: Path) -> None:
    cfg = EnforcementConfig(freshness_trigger=True)
    paths = write_cursor_hooks(cfg, tmp_path, hook_command="scaffold hook")
    script_path, hooks_path = paths
    assert script_path.exists()
    assert script_path.name == "scaffold-index.sh"
    # Script must be executable.
    assert script_path.stat().st_mode & 0o111
    assert is_router_shim(script_path.read_text())
    data = json.loads(hooks_path.read_text())
    assert data["version"] == 1
    assert data["hooks"]["afterFileEdit"][0]["command"] == f"./{INDEX_HOOK_REL_PATH}"


def test_resolve_hook_command_prefers_light_entry_point(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import sys

    from agentscaffold.hooks.generators.cursor import resolve_hook_command

    (tmp_path / "python").write_text("")
    monkeypatch.setattr(sys, "executable", str(tmp_path / "python"))
    assert resolve_hook_command() == "scaffold hook"
    (tmp_path / "scaffold-hook").write_text("")
    assert resolve_hook_command() == str(tmp_path / "scaffold-hook")


def test_write_cursor_hooks_dry_run(tmp_path: Path) -> None:
    cfg = EnforcementConfig(freshness_trigger=True)
    paths = write_cursor_hooks(cfg, tmp_path, dry_run=True)
    assert len(paths) == 2
    assert not paths[0].exists()
    assert not paths[1].exists()


def test_write_cursor_hooks_disabled_platform(tmp_path: Path) -> None:
    cfg = EnforcementConfig(
        freshness_trigger=True,
        platforms={"cursor": PlatformHooksConfig(enabled=False)},
    )
    assert write_cursor_hooks(cfg, tmp_path) == []


def test_write_cursor_hooks_no_freshness(tmp_path: Path) -> None:
    cfg = EnforcementConfig(freshness_trigger=False)
    assert write_cursor_hooks(cfg, tmp_path) == []


def test_write_cursor_hooks_merges_and_is_idempotent(tmp_path: Path) -> None:
    hooks_path = tmp_path / ".cursor" / "hooks.json"
    hooks_path.parent.mkdir(parents=True)
    hooks_path.write_text(
        json.dumps(
            {
                "version": 1,
                "hooks": {"beforeShellExecution": [{"command": "./guard.sh"}]},
            }
        )
    )
    cfg = EnforcementConfig(freshness_trigger=True)
    write_cursor_hooks(cfg, tmp_path)
    write_cursor_hooks(cfg, tmp_path)  # second run must not duplicate
    data = json.loads(hooks_path.read_text())
    assert data["hooks"]["beforeShellExecution"] == [{"command": "./guard.sh"}]
    assert len(data["hooks"]["afterFileEdit"]) == 1


# ---------------------------------------------------------------------------
# B.3a: write_cursor_mcp_json
# ---------------------------------------------------------------------------


def test_write_cursor_mcp_json_creates_file(tmp_path: Path) -> None:
    from agentscaffold.agents.cursor import write_cursor_mcp_json

    cursor_dir = tmp_path / ".cursor"
    write_cursor_mcp_json(cursor_dir)
    mcp_path = cursor_dir / "mcp.json"
    assert mcp_path.exists()
    data = json.loads(mcp_path.read_text())
    assert "mcpServers" in data
    assert "agentscaffold" in data["mcpServers"]


def test_write_cursor_mcp_json_skips_existing(tmp_path: Path, capsys) -> None:
    from agentscaffold.agents.cursor import write_cursor_mcp_json

    cursor_dir = tmp_path / ".cursor"
    cursor_dir.mkdir()
    mcp_path = cursor_dir / "mcp.json"
    original = {"mcpServers": {"other": {"command": "other"}}}
    mcp_path.write_text(json.dumps(original))

    write_cursor_mcp_json(cursor_dir)
    # Original content must be preserved
    data = json.loads(mcp_path.read_text())
    assert "other" in data["mcpServers"]


# ---------------------------------------------------------------------------
# The per-project config must not undo the single-server migration
#
# Since 0.10 one project-aware server serves every registered project, so a
# per-project `.cursor/mcp.json` in a registered root is the legacy registration
# that `scaffold mcp install --migrate` exists to retire. Generating one there
# reverts the migration along the documented upgrade path.
# ---------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def isolated_client_config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep the developer's real ``~/.cursor/mcp.json`` out of these results.

    The generator now consults the client config to decide whether a shared
    server already covers a repo, so without this the outcome of several tests
    would depend on whether whoever runs the suite happens to have AgentScaffold
    installed -- passing on one laptop and failing on the next.
    """
    monkeypatch.setenv("HOME", str(tmp_path / "clean-home"))


def _install_canonical_entry(home: Path) -> Path:
    """Put a canonical shared-server entry in the client config under *home*."""
    config = home / ".cursor" / "mcp.json"
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text(json.dumps({"mcpServers": {"agentscaffold": {"command": "scaffold"}}}))
    return config


def test_write_cursor_mcp_json_dry_run_writes_nothing_at_all(tmp_path: Path, capsys) -> None:
    """A dry run must not create the file *or* its parent directory.

    The directory matters: the writer used to run its own ``mkdir``, duplicating
    the one the caller already guarded, so a fix that only skips the file write
    would still leave ``.cursor/`` behind and pass a weaker assertion.
    """
    from agentscaffold.agents.cursor import write_cursor_mcp_json

    cursor_dir = tmp_path / ".cursor"
    write_cursor_mcp_json(cursor_dir, dry_run=True)

    assert not (cursor_dir / "mcp.json").exists()
    assert not cursor_dir.exists()
    assert "dry-run" in capsys.readouterr().out.lower()


def test_write_cursor_mcp_json_skipped_for_a_registered_root(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    """The reported regression: a registered root must not get a per-project file."""
    from agentscaffold.agents.cursor import write_cursor_mcp_json
    from agentscaffold.workspace_registry import register_workspace

    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    _install_canonical_entry(tmp_path / "home")
    root = tmp_path / "repo"
    root.mkdir()
    register_workspace(root)

    write_cursor_mcp_json(root / ".cursor")

    assert not (root / ".cursor" / "mcp.json").exists()
    assert "skip" in capsys.readouterr().out.lower()


def test_write_cursor_mcp_json_still_written_for_an_unregistered_root(tmp_path: Path) -> None:
    """Zero-config setup must survive the fix.

    A lone repo that has only ever run ``scaffold init`` is not in the registry
    and has no shared server, so the per-project file is its only registration.
    This fails if the skip is made unconditional.
    """
    from agentscaffold.agents.cursor import write_cursor_mcp_json

    root = tmp_path / "repo"
    root.mkdir()

    write_cursor_mcp_json(root / ".cursor")

    assert (root / ".cursor" / "mcp.json").exists()


def test_write_cursor_mcp_json_skipped_when_the_shared_server_is_already_installed(
    tmp_path: Path, monkeypatch
) -> None:
    """A project created after ``scaffold mcp install`` is not registered yet.

    Registration alone would miss it, so the documented quick start would hand a
    brand-new project two servers: ``scaffold init`` writes the per-project file
    and ``scaffold mcp install`` then adds the shared entry beside it.
    """
    from agentscaffold.agents.cursor import write_cursor_mcp_json

    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    _install_canonical_entry(tmp_path / "home")
    root = tmp_path / "repo"
    root.mkdir()  # deliberately never registered

    write_cursor_mcp_json(root / ".cursor")

    assert not (root / ".cursor" / "mcp.json").exists()


def test_write_cursor_mcp_json_skipped_for_a_registered_workspace_root(
    tmp_path: Path, monkeypatch
) -> None:
    """A workspace root whose projects live in subdirectories is registered too.

    ``scaffold project register`` records a lone repo as a workspace root holding
    one project at ``.``; a ``workspace.yaml`` records subdirectories. Matching
    only project paths passes the lone-repo test and still fails in the field.
    """
    from agentscaffold.agents.cursor import write_cursor_mcp_json
    from agentscaffold.workspace_registry import register_workspace

    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    _install_canonical_entry(tmp_path / "home")
    workspace = tmp_path / "ws"
    (workspace / "alpha").mkdir(parents=True)
    (workspace / "beta").mkdir(parents=True)
    register_workspace(workspace, projects=[("alpha", "alpha"), ("beta", "beta")])

    write_cursor_mcp_json(workspace / ".cursor")

    assert not (workspace / ".cursor" / "mcp.json").exists()


def test_write_cursor_mcp_json_matches_a_root_spelled_differently(
    tmp_path: Path, monkeypatch
) -> None:
    """The registry stores a resolved path; callers arrive with any spelling.

    Observed for real: the registry held ``/private/tmp/x`` while the working
    directory was ``/tmp/x``. A string comparison silently fails to match, the
    skip never fires, and the bug survives a test written with one spelling.
    """
    from agentscaffold.agents.cursor import write_cursor_mcp_json
    from agentscaffold.workspace_registry import register_workspace

    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    _install_canonical_entry(tmp_path / "home")
    real = tmp_path / "real"
    real.mkdir()
    link = tmp_path / "link"
    link.symlink_to(real, target_is_directory=True)
    register_workspace(real)

    write_cursor_mcp_json(link / ".cursor")

    assert not (link / ".cursor" / "mcp.json").exists()


def test_write_cursor_mcp_json_writes_when_the_registry_cannot_be_read(
    tmp_path: Path, monkeypatch
) -> None:
    """Generation must not depend on a readable registry.

    The lookup is advisory, so an unreadable registry falls back to the previous
    behaviour rather than failing the whole generate run. Anything written this
    way is caught by ``scaffold doctor``.
    """
    import agentscaffold.workspace_registry as registry_module
    from agentscaffold.agents.cursor import write_cursor_mcp_json

    def _boom(*args, **kwargs):
        raise OSError("registry unreadable")

    monkeypatch.setattr(registry_module, "load_registry", _boom)
    root = tmp_path / "repo"
    root.mkdir()

    write_cursor_mcp_json(root / ".cursor")

    assert (root / ".cursor" / "mcp.json").exists()


def test_write_cursor_mcp_json_names_the_install_step_when_no_server_is_registered(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    """Registered does not imply installed.

    ``scaffold project register`` only writes a registry row. Skipping on the
    strength of registration alone can leave a project with no server at all, so
    the skip has to say what to run.
    """
    from agentscaffold.agents.cursor import write_cursor_mcp_json
    from agentscaffold.workspace_registry import register_workspace

    monkeypatch.setenv("HOME", str(tmp_path / "home"))  # no canonical entry installed
    root = tmp_path / "repo"
    root.mkdir()
    register_workspace(root)

    write_cursor_mcp_json(root / ".cursor")

    assert not (root / ".cursor" / "mcp.json").exists()
    assert "scaffold mcp install" in capsys.readouterr().out


def test_run_cursor_setup_also_skips_a_registered_root(tmp_path: Path, monkeypatch) -> None:
    """``scaffold agents cursor`` is the second caller and the quieter route.

    Fixing only ``generate-all`` leaves this path recreating the same file.
    """
    from agentscaffold.agents.cursor import run_cursor_setup
    from agentscaffold.workspace_registry import register_workspace

    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    _install_canonical_entry(tmp_path / "home")
    root = tmp_path / "repo"
    root.mkdir()
    (root / "scaffold.yaml").write_text("framework:\n  project_name: repo\n")
    register_workspace(root)
    monkeypatch.chdir(root)

    run_cursor_setup()

    assert not (root / ".cursor" / "mcp.json").exists()


# ---------------------------------------------------------------------------
# B.4: Windsurf hook generator
# ---------------------------------------------------------------------------


def test_generate_windsurf_enforcement_section_builtins() -> None:
    cfg = EnforcementConfig(freshness_trigger=True, auto_orient=True)
    section = generate_windsurf_enforcement_section(cfg)
    assert "scaffold index --incremental" in section
    assert "scaffold orient" in section


def test_generate_windsurf_enforcement_section_no_builtins() -> None:
    cfg = EnforcementConfig(freshness_trigger=False, auto_orient=False)
    section = generate_windsurf_enforcement_section(cfg)
    assert "scaffold index" not in section
    assert "scaffold orient" not in section


def test_write_windsurf_hooks_creates_file(tmp_path: Path) -> None:
    cfg = EnforcementConfig()
    path = write_windsurf_hooks(cfg, tmp_path)
    assert path.exists()
    assert "Enforcement Rules" in path.read_text()


def test_write_windsurf_hooks_appends_to_existing(tmp_path: Path) -> None:
    cfg = EnforcementConfig()
    rules_path = tmp_path / ".windsurfrules"
    rules_path.write_text("# Existing rules\n")
    write_windsurf_hooks(cfg, tmp_path)
    content = rules_path.read_text()
    assert "Existing rules" in content
    assert "Enforcement Rules" in content


def test_write_windsurf_hooks_no_duplicate_section(tmp_path: Path) -> None:
    cfg = EnforcementConfig()
    write_windsurf_hooks(cfg, tmp_path)
    write_windsurf_hooks(cfg, tmp_path)  # second call
    content = (tmp_path / ".windsurfrules").read_text()
    assert content.count("## Enforcement Rules") == 1


def test_write_windsurf_hooks_dry_run(tmp_path: Path) -> None:
    cfg = EnforcementConfig()
    path = write_windsurf_hooks(cfg, tmp_path, dry_run=True)
    assert not path.exists()


def test_write_windsurf_hooks_platform_disabled(tmp_path: Path) -> None:
    cfg = EnforcementConfig(platforms={"windsurf": PlatformHooksConfig(enabled=False)})
    path = write_windsurf_hooks(cfg, tmp_path)
    assert not path.exists()


# ---------------------------------------------------------------------------
# B.5: HookEngine
# ---------------------------------------------------------------------------


def test_hook_engine_register_and_fire() -> None:
    engine = HookEngine()
    calls: list[dict] = []
    engine.register(HookEvent.SESSION_START, lambda **kw: calls.append(kw))
    engine.fire(HookEvent.SESSION_START, context="test")
    assert len(calls) == 1
    assert calls[0]["context"] == "test"


def test_hook_engine_disabled_no_fire() -> None:
    engine = HookEngine(enabled=False)
    calls: list = []
    engine.register(HookEvent.SESSION_START, lambda **kw: calls.append(1))
    engine.fire(HookEvent.SESSION_START)
    assert calls == []


def test_hook_engine_handler_exception_caught() -> None:
    engine = HookEngine()

    def bad_handler(**kw: Any) -> None:
        raise RuntimeError("boom")

    engine.register(HookEvent.SESSION_START, bad_handler)
    engine.fire(HookEvent.SESSION_START)  # must not raise


def test_hook_engine_multiple_handlers_called_in_order() -> None:
    engine = HookEngine()
    order: list[int] = []
    engine.register(HookEvent.SESSION_START, lambda **kw: order.append(1))
    engine.register(HookEvent.SESSION_START, lambda **kw: order.append(2))
    engine.fire(HookEvent.SESSION_START)
    assert order == [1, 2]


def test_hook_engine_unregister() -> None:
    engine = HookEngine()
    calls: list = []
    handler = lambda **kw: calls.append(1)  # noqa: E731
    engine.register(HookEvent.SESSION_START, handler)
    engine.unregister(HookEvent.SESSION_START, handler)
    engine.fire(HookEvent.SESSION_START)
    assert calls == []


def test_hook_engine_handler_count() -> None:
    engine = HookEngine()
    assert engine.handler_count(HookEvent.SESSION_START) == 0
    engine.register(HookEvent.SESSION_START, lambda **kw: None)
    assert engine.handler_count(HookEvent.SESSION_START) == 1


def test_hook_engine_toggle_enabled() -> None:
    engine = HookEngine()
    assert engine.enabled is True
    engine.enabled = False
    assert engine.enabled is False


# ---------------------------------------------------------------------------
# B.8: DomainManifest with file_patterns
# ---------------------------------------------------------------------------


def test_domain_manifest_file_patterns() -> None:
    from agentscaffold.domain_packs.manifest_schema import DomainManifest

    manifest = DomainManifest(name="trading", file_patterns=["libs/risk/**", "execution/**"])
    assert manifest.has_file_patterns is True
    assert manifest.cursor_always_apply is False


def test_domain_manifest_no_file_patterns_always_apply() -> None:
    from agentscaffold.domain_packs.manifest_schema import DomainManifest

    manifest = DomainManifest(name="trading")
    assert manifest.has_file_patterns is False
    assert manifest.cursor_always_apply is True


def test_domain_manifest_trading_has_patterns() -> None:
    from pathlib import Path

    import yaml

    from agentscaffold.domain_packs.manifest_schema import DomainManifest

    manifest_path = (
        Path(__file__).parent.parent
        / "src"
        / "agentscaffold"
        / "domains"
        / "trading"
        / "manifest.yaml"
    )
    data = yaml.safe_load(manifest_path.read_text())
    manifest = DomainManifest(**data)
    assert manifest.has_file_patterns
    assert any("risk" in p for p in manifest.file_patterns)


# ---------------------------------------------------------------------------
# Mixed-editor generation: JSON-safe commands and duplicate collapse
# ---------------------------------------------------------------------------

_DEFAULT_EDIT_MATCHER = "Edit|Write|NotebookEdit"
_INDEX_SHIM = f"./{INDEX_HOOK_REL_PATH}"
_SKILLS_ADAPTER = "./.cursor/hooks/scaffold-skills.sh"
_RAW_INDEX = "scaffold index --incremental"
_SKILLS_COMMAND = "scaffold agents skills --if-standards-changed"
_ORIENT = "scaffold orient"


def _commands(payload: dict[str, Any], event: str) -> list[tuple[str, str]]:
    entries = payload["hooks"].get(event, [])
    return [(entry["matcher"], entry["hooks"][0]["command"]) for entry in entries]


def _field_report_config(**overrides: Any) -> EnforcementConfig:
    values: dict[str, Any] = {
        "freshness_trigger": True,
        "auto_orient": True,
        "rules": [
            HookRuleConfig(event=HookEvent.SESSION_START, command=_ORIENT),
            HookRuleConfig(
                event=HookEvent.POST_TOOL_USE,
                matcher=_DEFAULT_EDIT_MATCHER,
                command=_RAW_INDEX,
            ),
            HookRuleConfig(
                event=HookEvent.POST_TOOL_USE,
                matcher=_DEFAULT_EDIT_MATCHER,
                command=_SKILLS_COMMAND,
            ),
        ],
    }
    values.update(overrides)
    return EnforcementConfig(**values)


def test_generate_collapses_duplicate_index_and_orient_rules() -> None:
    payload = generate_claude_code_hooks(_field_report_config(), include_builtins=True)
    post = _commands(payload, "PostToolUse")
    start = _commands(payload, "SessionStart")
    assert post == [
        (_DEFAULT_EDIT_MATCHER, _INDEX_SHIM),
        (_DEFAULT_EDIT_MATCHER, _SKILLS_ADAPTER),
    ]
    assert start == [("", _SESSION_ADAPTER)]
    assert _RAW_INDEX not in [command for _, command in post]
    assert _SKILLS_COMMAND not in [command for _, command in post]


def test_generate_keeps_raw_index_when_builtins_are_off() -> None:
    payload = generate_claude_code_hooks(
        _field_report_config(freshness_trigger=False, auto_orient=False),
        include_builtins=False,
    )
    post = _commands(payload, "PostToolUse")
    assert (_DEFAULT_EDIT_MATCHER, _RAW_INDEX) in post
    assert (_DEFAULT_EDIT_MATCHER, _SKILLS_ADAPTER) in post
    assert _INDEX_SHIM not in [command for _, command in post]
    assert _commands(payload, "SessionStart") == [("", _SESSION_ADAPTER)]


def test_generate_does_not_drop_explicit_index_when_freshness_builtin_is_off() -> None:
    payload = generate_claude_code_hooks(
        _field_report_config(freshness_trigger=False, auto_orient=True),
        include_builtins=True,
    )
    post = [command for _, command in _commands(payload, "PostToolUse")]
    assert _RAW_INDEX in post
    assert _INDEX_SHIM not in post


def test_generate_does_not_infer_equivalence_for_flags_pipelines_or_matchers() -> None:
    cfg = EnforcementConfig(
        freshness_trigger=True,
        auto_orient=False,
        rules=[
            HookRuleConfig(
                event=HookEvent.POST_TOOL_USE,
                matcher=_DEFAULT_EDIT_MATCHER,
                command="scaffold index --incremental --embeddings",
            ),
            HookRuleConfig(
                event=HookEvent.POST_TOOL_USE,
                matcher=_DEFAULT_EDIT_MATCHER,
                command="scaffold index --incremental | cat",
            ),
            HookRuleConfig(
                event=HookEvent.POST_TOOL_USE,
                matcher="Edit",
                command=_RAW_INDEX,
            ),
            HookRuleConfig(
                event=HookEvent.POST_TOOL_USE,
                matcher=_DEFAULT_EDIT_MATCHER,
                command="/usr/bin/scaffold index --incremental",
            ),
            HookRuleConfig(
                event=HookEvent.POST_TOOL_USE,
                matcher=_DEFAULT_EDIT_MATCHER,
                command="scaffold agents skills --if-standards-changed --force",
            ),
        ],
    )
    payload = generate_claude_code_hooks(cfg, include_builtins=True)
    post = _commands(payload, "PostToolUse")
    commands = [command for _, command in post]
    assert "scaffold index --incremental --embeddings" in commands
    assert "scaffold index --incremental | cat" in commands
    assert ("Edit", _RAW_INDEX) in post
    assert "/usr/bin/scaffold index --incremental" in commands
    assert "scaffold agents skills --if-standards-changed --force" in commands
    assert (_DEFAULT_EDIT_MATCHER, _INDEX_SHIM) in post


def test_generate_preserves_custom_commands_and_order() -> None:
    cfg = EnforcementConfig(
        freshness_trigger=True,
        auto_orient=True,
        rules=[
            HookRuleConfig(
                event=HookEvent.PRE_TOOL_USE,
                matcher="Edit|Write",
                command="scaffold validate --pre-edit",
            ),
            HookRuleConfig(
                event=HookEvent.POST_TOOL_USE,
                matcher=_DEFAULT_EDIT_MATCHER,
                command=_SKILLS_COMMAND,
            ),
            HookRuleConfig(
                event=HookEvent.POST_TOOL_USE,
                matcher="Bash",
                command="echo custom",
            ),
        ],
    )
    payload = generate_claude_code_hooks(cfg, include_builtins=True)
    assert _commands(payload, "PreToolUse") == [("Edit|Write", "scaffold validate --pre-edit")]
    post = _commands(payload, "PostToolUse")
    assert post[0] == (_DEFAULT_EDIT_MATCHER, _SKILLS_ADAPTER)
    assert post[1] == ("Bash", "echo custom")
    assert post[2] == (_DEFAULT_EDIT_MATCHER, _INDEX_SHIM)


def test_generate_session_start_rewrites_orient_to_json_adapter() -> None:
    payload = generate_claude_code_hooks(_field_report_config(), include_builtins=True)
    assert _commands(payload, "SessionStart") == [("", _SESSION_ADAPTER)]


def test_write_claude_code_hooks_is_stable_across_regeneration(tmp_path: Path) -> None:
    cfg = _field_report_config()
    first = write_claude_code_hooks(cfg, tmp_path)
    snapshot = {
        "settings": first.read_text(),
        "index": (tmp_path / INDEX_HOOK_REL_PATH).read_text(),
        "skills": (tmp_path / ".cursor" / "hooks" / "scaffold-skills.sh").read_text(),
        "session": (tmp_path / ".cursor" / "hooks" / "scaffold-session.sh").read_text(),
    }
    second = write_claude_code_hooks(cfg, tmp_path)
    assert second.read_text() == snapshot["settings"]
    assert (tmp_path / INDEX_HOOK_REL_PATH).read_text() == snapshot["index"]
    skills_path = tmp_path / ".cursor" / "hooks" / "scaffold-skills.sh"
    session_path = tmp_path / ".cursor" / "hooks" / "scaffold-session.sh"
    assert skills_path.read_text() == snapshot["skills"]
    assert session_path.read_text() == snapshot["session"]
    data = json.loads(second.read_text())
    post = [entry["hooks"][0]["command"] for entry in data["hooks"]["PostToolUse"]]
    start = [entry["hooks"][0]["command"] for entry in data["hooks"]["SessionStart"]]
    assert post.count(_INDEX_SHIM) == 1
    assert post.count(_SKILLS_ADAPTER) == 1
    assert start == [_SESSION_ADAPTER]
    assert _RAW_INDEX not in post
    assert skills_path.stat().st_mode & 0o111
    assert session_path.stat().st_mode & 0o111
    assert "claude-session-start --scope project" in session_path.read_text()


def _write_fake_scaffold(bindir: Path, *, stdout: str, stderr: str, exit_code: int) -> Path:
    bindir.mkdir(parents=True, exist_ok=True)
    script = bindir / "scaffold"
    script.write_text(
        "#!/bin/sh\n"
        f"printf '%s' {json.dumps(stdout)}\n"
        f"printf '%s' {json.dumps(stderr)} >&2\n"
        f"exit {exit_code}\n"
    )
    script.chmod(0o755)
    return script


def _run_skills_adapter(
    script: Path,
    *,
    cwd: Path,
    env: dict[str, str],
    stdin: str = '{"tool_input":{"file_path":"src/main.py"}}',
) -> Any:
    return subprocess.run(
        [str(script)],
        input=stdin,
        cwd=str(cwd),
        env=env,
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )


@pytest.mark.parametrize(
    ("stdout", "stderr", "cli_exit", "expected_exit"),
    [
        ("", "", 0, 0),
        ("wrote skills\n", "note\n", 0, 0),
        ("", "boom\n", 1, 1),
        ("advisory\n", "warn\n", 2, 1),
    ],
)
def test_skills_adapter_emits_json_and_preserves_status(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    stdout: str,
    stderr: str,
    cli_exit: int,
    expected_exit: int,
) -> None:
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "xdg-state"))
    (tmp_path / "xdg-state").mkdir()
    bindir = tmp_path / "bin with spaces"
    fake = _write_fake_scaffold(bindir, stdout=stdout, stderr=stderr, exit_code=cli_exit)
    monkeypatch.setattr(
        "agentscaffold.hooks.generators.cursor.resolve_scaffold_bin",
        lambda: str(fake),
    )
    monkeypatch.setattr(
        "agentscaffold.hooks.generators.claude_code.resolve_scaffold_bin",
        lambda: str(fake),
        raising=False,
    )
    write_claude_code_hooks(_field_report_config(), tmp_path)
    script = tmp_path / ".cursor" / "hooks" / "scaffold-skills.sh"
    env = {
        **os.environ,
        "PATH": f"{bindir}{os.pathsep}{os.environ.get('PATH', '')}",
        "HOME": str(home),
    }
    result = _run_skills_adapter(script, cwd=tmp_path, env=env)
    assert result.stdout == "{}\n"
    json.loads(result.stdout)
    if stdout:
        assert stdout.strip() in result.stderr
    if stderr:
        assert stderr.strip() in result.stderr
    assert result.returncode == expected_exit
    if stdout:
        assert stdout not in result.stdout


def test_skills_adapter_missing_binary_fails_with_json_stdout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    missing = tmp_path / "missing bin" / "scaffold"
    monkeypatch.setattr(
        "agentscaffold.hooks.generators.cursor.resolve_scaffold_bin",
        lambda: str(missing),
    )
    monkeypatch.setattr(
        "agentscaffold.hooks.generators.claude_code.resolve_scaffold_bin",
        lambda: str(missing),
        raising=False,
    )
    write_claude_code_hooks(_field_report_config(), tmp_path)
    script = tmp_path / ".cursor" / "hooks" / "scaffold-skills.sh"
    env = {"PATH": "/usr/bin:/bin", "HOME": str(home)}
    result = _run_skills_adapter(script, cwd=tmp_path, env=env)
    assert result.stdout == "{}\n"
    assert result.returncode != 0


def test_skills_adapter_does_not_change_policy_exit_two(tmp_path: Path) -> None:
    cfg = EnforcementConfig(
        freshness_trigger=False,
        auto_orient=False,
        rules=[
            HookRuleConfig(
                event=HookEvent.PRE_TOOL_USE,
                matcher="Edit|Write",
                command="scaffold validate --pre-edit",
            )
        ],
    )
    payload = generate_claude_code_hooks(cfg, include_builtins=False)
    assert _commands(payload, "PreToolUse") == [("Edit|Write", "scaffold validate --pre-edit")]


def test_skills_wrap_only_on_default_post_tool_use_matcher() -> None:
    cfg = EnforcementConfig(
        freshness_trigger=False,
        auto_orient=False,
        rules=[
            HookRuleConfig(
                event=HookEvent.PRE_TOOL_USE,
                matcher=_DEFAULT_EDIT_MATCHER,
                command=_SKILLS_COMMAND,
            ),
            HookRuleConfig(
                event=HookEvent.POST_TOOL_USE,
                matcher="Edit",
                command=_SKILLS_COMMAND,
            ),
            HookRuleConfig(
                event=HookEvent.POST_TOOL_USE,
                matcher=_DEFAULT_EDIT_MATCHER,
                command=_SKILLS_COMMAND,
            ),
        ],
    )
    payload = generate_claude_code_hooks(cfg, include_builtins=False)
    assert _commands(payload, "PreToolUse") == [(_DEFAULT_EDIT_MATCHER, _SKILLS_COMMAND)]
    post = _commands(payload, "PostToolUse")
    assert ("Edit", _SKILLS_COMMAND) in post
    assert (_DEFAULT_EDIT_MATCHER, _SKILLS_ADAPTER) in post
    assert (_DEFAULT_EDIT_MATCHER, _SKILLS_COMMAND) not in post


def test_write_does_not_overwrite_custom_script_at_adapter_path(tmp_path: Path) -> None:
    custom = tmp_path / ".cursor" / "hooks" / "scaffold-skills.sh"
    custom.parent.mkdir(parents=True)
    custom.write_text("#!/bin/sh\necho custom-skills\n")
    cfg = EnforcementConfig(
        freshness_trigger=False,
        auto_orient=False,
        rules=[
            HookRuleConfig(
                event=HookEvent.POST_TOOL_USE,
                matcher=_DEFAULT_EDIT_MATCHER,
                command=_SKILLS_ADAPTER,
            )
        ],
    )
    write_claude_code_hooks(cfg, tmp_path)
    assert custom.read_text() == "#!/bin/sh\necho custom-skills\n"
    data = json.loads((tmp_path / ".claude" / "settings.json").read_text())
    assert data["hooks"]["PostToolUse"][0]["hooks"][0]["command"] == _SKILLS_ADAPTER


def test_write_preserves_unrelated_settings_keys(tmp_path: Path) -> None:
    settings = tmp_path / ".claude" / "settings.json"
    settings.parent.mkdir(parents=True)
    settings.write_text(json.dumps({"model": "custom-model", "permissions": {"allow": ["Read"]}}))
    write_claude_code_hooks(_field_report_config(), tmp_path)
    data = json.loads(settings.read_text())
    assert data["model"] == "custom-model"
    assert data["permissions"] == {"allow": ["Read"]}
    assert "hooks" in data
