# macOS Drive baseline

The main branch preserves the December 20, 2026 MacBook Air setup built on upstream v0.3.0. It uses one in-memory planner thread per Drive task, accepts speech during a task, checks goal completion and records optional local trials. It also includes the local input policy, history management, held-key fixes and stable signing selection. Signing identities, app permissions, credentials, personal preferences and recordings stay on the original Mac.

## Reproducing the profile

Use the app and Python source from the same commit. The app supplied `--app-provider chatgpt:gpt-6.3-astra --stt parakeet:v3` to the brain. The default decider in this source is `openai:gpt-6-luna`. Availability and cost depend on the account. The tested session used Drive with screen capture. Build instructions in the upstream README apply to source builds. The fork uses stable local signing by default.

The [optional configuration](air-profile.example.toml) reflects the active user-level configuration with a portable log path. It is not enabled by cloning. Review the values before merging them into the user configuration at `~/.config/freefall/config.toml`. The time and turn limits are effectively unbounded. Set practical limits for unattended runs. Trial recording requires FFmpeg and stores screen video, task text and timing data under `~/.freefall/recordings`. Keep that directory private. Recording does not save a resumable Codex thread.

## Scope of the snapshot

* For local owner Drive, double Escape and Stop remain available. Ordinary input continues alongside the agent. The stale-coordinate check is disabled in this mode. Known secure fields remain masked, but the client can continue on a web page whose focus cannot be verified. Treat any visible data as potentially shared.
* The successful rhythm experiment used an external Script Editor program. No personal scripts or game recordings are included.
* The separate [Drive lab](https://github.com/Yikizi/freefall/tree/lab/drive) tests persistent question panels and isolated JS monitors on a newer upstream base, with upstream input and web-focus defaults. Compare individual changes before porting them across branches.
* Keep prospective upstream fixes small and base them on current upstream main. Check open issues and pull requests before proposing a duplicate. Run the checks in [CONTRIBUTING.md](../CONTRIBUTING.md) before submission.
