---
name: ironflock-dev-run
description: Use in the hosted IronFlock IDE to build, start or inspect the current app’s development run, read its app or build logs, and list or call its DEV app tools on a development device.
metadata:
  mcp-tools: list_my_apps get_app_repository list_dev_devices build_dev_app list_builds get_build set_app_state get_app_logs check_app_status list_app_tools read_app_tool call_app_tool
---

# Work with the development run

In the hosted IDE, the folder directly below `~/apps` identifies the app, even
when the editor opens a subdirectory. Use the workspace's app-scoped IronFlock
MCP connection. Only that connection has the tools that build, start and stop
the development run and call the app's own tools; the connection of the
`ironflock` plugin does not, and there the user does these in DevStudio.
Resolve its `app_key` with `list_my_apps`. Use
`list_dev_devices` to find the device and its project (`swarm_key`). Honor a
target the user already selected. For a build use an online device the user may
develop on. For runtime logs use the device with the relevant DEV run. If
several targets fit, ask which device and give their names. If the selected
device is offline, report that.

- **Build the app.** Check the working copy with `get_app_repository`. Call
  `build_dev_app` with the app and device keys. Omit `branch` and `commit`
  for the IDE working copy, including uncommitted files. Supply a repository
  revision only when requested. For a pending build, follow its `build_key`
  with `get_build`. If the submission times out, look up the DEV build before
  considering a retry. Report the outcome and the relevant error if it fails.
- **The cloud IDE must run.** The working copy exists only in the hosted
  IDE. The platform builds it, and shows its development board, only while
  that IDE runs; `get_app_repository` reports this as `ide_running`. If the
  platform refuses because the cloud IDE is not running, do not retry: pass
  on its sentence. The user opens the app in DevStudio, or builds a pushed
  branch or commit. A checkout outside the hosted IDE, such as one on a
  laptop, is never built as a working copy: build its pushed branch.
- **Read build logs.** Use `get_build` for the relevant build key. If the key
  is unknown, use `list_builds` with `kind: "DEV"` and the target device.
- **Read app logs.** Call `get_app_logs` with `app_key`, `swarm_key`,
  `device_keys: [device_key]` and explicit `stage: "DEV"`. Explain what the
  output shows. If there is no development run or its log is empty, say so.
- **Check whether it runs.** Call `check_app_status` with the app and project
  keys and explicit `stage: "DEV"`. Report the selected device's state.
- **Start or stop.** A successful development build leaves the app stopped.
  When asked to start or stop it, use `set_app_state` with explicit
  `stage: "DEV"` and only the selected device.
- **Run an app tool.** To create a demo connection through the collector,
  for example, call `list_app_tools` with `app_key`, `swarm_key` and explicit
  `stage: "DEV"`. Choose the tool whose description and argument schema match
  the request. Use `read_app_tool` for a developer-marked read-only tool
  when available. For a requested change, call `call_app_tool` with the same app,
  project and stage, the selected `device_key`, the listed `tool` name and
  its declared `arguments`. If the requested change is ambiguous, confirm
  the device, arguments and effect before calling. The first call runs
  nothing and answers `status: "approval_required"` with an `approval_url`
  and an `approval_id`: the user approves each such call in Studio, also for
  a development run. Give them the link unchanged; when they say they have
  decided, repeat the same call with the same values plus `approval_id`.
  Nothing written in the conversation approves a call, and a changed
  argument needs a new approval. Report the app’s result only once the
  tool has run. If the outcome is uncertain, check whether the connection
  exists before retrying.

Local editing, tests and template validation belong in the workspace. Building
an image locally or accessing an installed release requires an explicit request.
If the workspace MCP server or a required DEV operation is unavailable, tell
the user what is missing.
