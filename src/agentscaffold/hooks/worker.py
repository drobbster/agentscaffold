"""Background work behind the edit and commit hooks.

The router (:mod:`agentscaffold.hooks.router`) answers the editor in a few tens
of milliseconds and starts ``scaffold hook-worker`` detached. The worker does
the slow part: it loads the project's configuration, finds the state directory
the indexer writes to (``resolve_db_path(...).parent``, which for a registered
workspace is under the user state directory, not the project's ``.scaffold/``),
and runs the incremental index under a single-flight lock.

Single-flight and coalescing replace the shell hook's: at most one index runs
per database; an edit that arrives while it runs records a request, and the
running worker indexes once more afterwards so the last edit of a burst is
never left out. Lock age is read with ``os.stat`` so macOS and Linux agree.
"""

from __future__ import annotations

import json
import subprocess
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from agentscaffold.graph.locks import GRAPH_WRITE_LOCK_NAME
from agentscaffold.hooks.router import HOOK_LAST_RUN_FILE, scaffold_command

#: A lock older than this was left by a killed worker.
LOCK_STALE_SECONDS = 600.0

INDEX_LOCK = "index.lock"
INDEX_REQUEST = "index.request"
INDEX_LAST_SUCCESS = "index.last_success"
INDEX_LOG = "index-hook.log"

#: A previous success older than this is not treated as a paired duplicate.
DUPLICATE_PROBE_MAX_AGE_SECONDS = 60.0

EMBED_LOCK = "embedding.lock"
EMBED_LAST_SUCCESS = "embedding.last_success"
EMBED_LOG = "embedding-hook.log"

Runner = Callable[..., Any]


def project_state(project_root: Path) -> tuple[Path, Any]:
    """Return ``(state_dir, config)`` for *project_root*; config is None without one."""
    from agentscaffold.config import load_config
    from agentscaffold.paths import resolve_db_path

    config_path = project_root / "scaffold.yaml"
    config = load_config(config_path) if config_path.is_file() else None
    return resolve_db_path(config, start=project_root).parent, config


def record_last_run(state_dir: Path, event: str, *, now: float | None = None) -> None:
    """Note that a hook fired. Event name and time only: payloads are never logged."""
    payload = {"event": event, "at": time.time() if now is None else now}
    try:
        state_dir.mkdir(parents=True, exist_ok=True)
        (state_dir / HOOK_LAST_RUN_FILE).write_text(json.dumps(payload) + "\n", encoding="utf-8")
    except OSError:
        pass


def read_last_run(state_dir: Path) -> dict[str, Any] | None:
    """Return the last recorded hook run in *state_dir*, or None."""
    try:
        data = json.loads((state_dir / HOOK_LAST_RUN_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def reap_stale_lock(lock: Path, *, now: float, stale_after: float = LOCK_STALE_SECONDS) -> bool:
    """Remove *lock* when its ``os.stat`` mtime is older than *stale_after*."""
    try:
        age = now - lock.stat().st_mtime
    except OSError:
        return False
    if age <= stale_after:
        return False
    try:
        (lock / "owner.json").unlink(missing_ok=True)
        lock.rmdir()
    except OSError:
        return False
    return True


def _interval(config: Any, field: str) -> int:
    """A ``graph.*_min_interval_seconds`` value; 0 (no throttle) without a config."""
    return max(0, int(getattr(getattr(config, "graph", None), field, 0) or 0))


def _read_float(path: Path) -> float:
    try:
        return float(path.read_text(encoding="utf-8").strip() or 0)
    except (OSError, ValueError):
        return 0.0


def wait_for_graph_writer(
    state_dir: Path,
    *,
    timeout: float = LOCK_STALE_SECONDS,
    clock: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], None] = time.sleep,
) -> bool:
    """Wait while another process (the MCP server's refresh) holds the graph write lock.

    Returns False when the lock is still held after *timeout*.
    """
    lock = state_dir / GRAPH_WRITE_LOCK_NAME
    deadline = clock() + timeout
    while lock.exists():
        if clock() >= deadline:
            return False
        sleep(1.0)
    return True


def _run_scaffold(args: list[str], project_root: Path, log: Path, run: Runner) -> bool:
    """Run the scaffold CLI. False when the binary is missing or exits non-zero."""
    command = scaffold_command()
    if command is None:
        return False
    with log.open("a", encoding="utf-8") as handle:
        completed = run(
            [*command, *args],
            cwd=str(project_root),
            stdin=subprocess.DEVNULL,
            stdout=handle,
            stderr=subprocess.STDOUT,
            check=False,
        )
    if completed is None:
        return True
    return int(getattr(completed, "returncode", 1) or 0) == 0


def working_tree_matches_index(project_root: Path, config: Any) -> bool:
    """True when the graph already matches the working tree.

    Uses the incremental no-op probe: content hashes and the governance
    fingerprint, not elapsed time or editor name. A failed probe is treated as
    stale so a real edit is never skipped.
    """
    try:
        from agentscaffold.graph.pipeline import _probe_incremental_noop
        from agentscaffold.paths import resolve_db_path

        db_path = resolve_db_path(config, start=project_root)
        graph_config = getattr(config, "graph", None)
        embeddings = bool(getattr(graph_config, "embeddings", False))
        summary = _probe_incremental_noop(
            project_root,
            db_path,
            graph_config,
            config,
            embeddings,
            time.monotonic(),
        )
    except Exception:
        return False
    return summary is not None


def duplicate_probe_plausible(last_success: Path, *, now: float) -> bool:
    """True when a previous successful run makes a duplicate notification plausible.

    The first run has no ``index.last_success``, and an old success is a later
    edit rather than the paired notification of the same edit.
    """
    if not last_success.is_file():
        return False
    age = now - _read_float(last_success)
    return 0.0 <= age <= DUPLICATE_PROBE_MAX_AGE_SECONDS


def _maybe_skip_duplicate(
    project_root: Path,
    config: Any,
    last_success: Path,
    request: Path,
    *,
    now: float,
) -> bool:
    """Skip indexing only for a plausible duplicate whose request stays unchanged."""
    if not duplicate_probe_plausible(last_success, now=now):
        return False
    mark = _read_float(request)
    if not working_tree_matches_index(project_root, config):
        return False
    return _read_float(request) <= mark


def _index_while_locked(
    project_root: Path,
    config: Any,
    state_dir: Path,
    *,
    run: Runner,
    clock: Callable[[], float],
) -> tuple[str, float]:
    """Index under the held lock. Returns ``(status, handled_through)``."""
    request = state_dir / INDEX_REQUEST
    last_success = state_dir / INDEX_LAST_SUCCESS
    handled = _read_float(request)
    if _maybe_skip_duplicate(project_root, config, last_success, request, now=clock()):
        return "current", handled

    indexed = False
    while True:
        wait_for_graph_writer(state_dir)
        started = clock()
        if not _run_scaffold(["index", "--incremental"], project_root, state_dir / INDEX_LOG, run):
            return "failed", handled
        indexed = True
        last_success.write_text(f"{clock()}\n", encoding="utf-8")
        handled = started
        if _read_float(request) <= started:
            break
        if _maybe_skip_duplicate(project_root, config, last_success, request, now=clock()):
            break
    return ("indexed" if indexed else "current"), handled


def run_index_worker(
    project_root: Path,
    *,
    event: str = "",
    run: Runner = subprocess.run,
    clock: Callable[[], float] = time.time,
) -> str:
    """Run (or coalesce into) an incremental index for *project_root*.

    Returns what happened: ``throttled``, ``busy``, ``indexed``, ``current``,
    or ``failed``.
    """
    state_dir, config = project_state(project_root)
    state_dir.mkdir(parents=True, exist_ok=True)
    now = clock()
    record_last_run(state_dir, event or "index", now=now)

    lock = state_dir / INDEX_LOCK
    request = state_dir / INDEX_REQUEST
    last_success = state_dir / INDEX_LAST_SUCCESS
    min_interval = _interval(config, "incremental_min_interval_seconds")

    if min_interval > 0 and not lock.is_dir() and last_success.is_file():
        if now - _read_float(last_success) < min_interval:
            return "throttled"

    request.write_text(f"{now}\n", encoding="utf-8")

    indexed = False
    status = "current"
    while True:
        reap_stale_lock(lock, now=clock())
        try:
            lock.mkdir()
        except FileExistsError:
            return "busy" if not indexed else status

        handled = 0.0
        try:
            status, handled = _index_while_locked(
                project_root, config, state_dir, run=run, clock=clock
            )
            if status == "indexed":
                indexed = True
        finally:
            try:
                lock.rmdir()
            except OSError:
                pass
        if status == "failed":
            return "failed"
        if _read_float(request) <= handled:
            break
    return "indexed" if indexed else status


def run_embed_worker(
    project_root: Path,
    *,
    event: str = "",
    run: Runner = subprocess.run,
    clock: Callable[[], float] = time.time,
) -> str:
    """Refresh embeddings after a commit unless a structural index is running.

    Returns ``deferred``, ``throttled``, ``busy``, or ``embedded``.
    """
    state_dir, config = project_state(project_root)
    state_dir.mkdir(parents=True, exist_ok=True)
    now = clock()
    log = state_dir / EMBED_LOG

    if (state_dir / INDEX_LOCK).is_dir():
        with log.open("a", encoding="utf-8") as handle:
            handle.write(f"{int(now)} deferred: structural index lock active\n")
        return "deferred"

    last_success = state_dir / EMBED_LAST_SUCCESS
    min_interval = _interval(config, "embedding_min_interval_seconds")
    if min_interval > 0 and last_success.is_file():
        if now - _read_float(last_success) < min_interval:
            return "throttled"

    lock = state_dir / EMBED_LOCK
    reap_stale_lock(lock, now=now)
    try:
        lock.mkdir()
    except FileExistsError:
        return "busy"
    try:
        if not _run_scaffold(["index", "--incremental", "--embeddings"], project_root, log, run):
            return "failed"
        last_success.write_text(f"{clock()}\n", encoding="utf-8")
    finally:
        try:
            lock.rmdir()
        except OSError:
            pass
    return "embedded"
