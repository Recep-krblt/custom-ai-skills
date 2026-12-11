# Surgical Code Edits & Terminal Log Pruning (Token Economy)

## 1. PowerShell & Terminal Output Filtering
Never dump unfiltered `cat`, `Get-Content`, or raw test output into the context window:
- **RTK CLI Proxy (Single Dev Commands):** Prefix high-noise commands with `rtk` (`rtk git status`, `rtk git diff`, `rtk git log`, `rtk go test ./...`, `rtk pytest`, `rtk npm test`, `rtk cargo test`) when `rtk` is installed (`RTK_TELEMETRY_DISABLED=1`). Do not wrap machine-parsed flags (`--porcelain`, `rev-parse`) or multi-line PowerShell scripts with `rtk`.
- **Stack Trace / Test Failure Filtering:**
  ```powershell
  dotnet test 2>&1 | Select-String -Pattern "FAIL|Error|Exception" -Context 0, 2
  ```
- **Large File / Log Inspection:**
  ```powershell
  Get-Content "app.log" -Tail 50
  Get-Content "large_data.json" -TotalCount 20
  ```
- **Scoped Directory Search:**
  ```powershell
  Get-ChildItem -Path . -Exclude "node_modules", ".git", "dist", "build" -Recurse -Filter "*.ts" | Select-Object -First 30 FullName
  ```

---

## 2. Surgical Code Editing (`edit_file` vs Full Rewrite)
- **Zero Fluff:** Omit conversational filler; focus directly on diagnosis, file paths, and minimal diffs.
- **Targeted Edits Only:** If 3 lines change in a 500-line file, never rewrite the full file—use `edit_file`.
- **Read Before Edit:** Always verify exact target lines and whitespace with `read_file` before calling `edit_file` to prevent retry loops.

---

## 3. Map-First Lookup, Subagent Offloading & Windows UTF-8
- **Map-First Lookup:** Run `python "$HOME/.gemini/config/skills/token-and-context-ops/scripts/generate_repo_map.py" . --find "<symbol>"` to locate exact symbol line ranges (`Lxx`) before reading files (see [repo-map-guide.md](repo-map-guide.md)).
- **Subagent Offloading:** When scanning `10+` files or noisy build logs, delegate to `invoke_subagent` (`TypeName: "research"`) and return only `file#Lx-Ly` evidence.
- **Windows Console UTF-8:**
  ```powershell
  [Console]::OutputEncoding = [System.Text.Encoding]::UTF8
  $env:PYTHONIOENCODING = "utf-8"
  ```

---

## 4. Antigravity Runtime Latency & Parallel Tool Batching
- **Local Fast-Path `read_file` vs Shell Pipelines:** Built-in `read_file` runs on the local allowlist (`0` cloud safety latency, up to `800` lines / `46 KB` per call), whereas shell pipelines (`|`, `&&`, `;`) escalate to serial cloud review. Never shell out to `cat`/`Get-Content`/`rg` pipelines just to read files.
- **Same-Turn Parallel Batching:** Pack independent `read_file` calls (whole file if `<=800` lines, `StartLine`–`EndLine` slices if `>800` lines) and non-overlapping `edit_file` edits into a **single parallel turn** instead of serial 1-tool turns (cuts per-turn TTFT overhead to `1/N`).
- **Synchronous Wait Window on Windows:** For non-daemon `run_command` calls expected to finish within `10s`, pass `WaitMsBeforeAsync: 5000`–`10000` so fast checks return in the current turn without spawning an extra async wakeup turn.
