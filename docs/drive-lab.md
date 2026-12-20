# Drive experiments

This branch is for testing on macOS. The fork’s main branch tracks upstream. Keep each proposed upstream fix on its own branch from current upstream main, with a reproducer and a focused regression test.

## What to try

* Give Drive a task that needs several observations. Interrupt a plan, then answer a question by voice or text. Check the same task and planner thread continue. The planner thread lives in memory for one task. Restarting the process loses it.
* Use a synthetic screen with a moving target. Start two named monitors, pause one, inspect both, resume and stop. Check that changing the foreground app, ending the task and pressing Escape twice stop further input.
* For local review only, enable `record_trials` with FFmpeg installed. Treat the resulting video, timeline and task text as sensitive. Recording defaults to off. Keep recordings out of Git and public issues.

## Local monitor interface

The macOS brain requires the QuickJS dependency from the Python project. Run both the app and brain from this branch. The monitor tool is available to the verified owner’s full-screen Drive planner. It accepts a crop in screenshot coordinates and a synchronous JavaScript function body. The following example observes a pixel without sending any input.

```json
{
  "op": "start",
  "name": "indicator",
  "region": [100, 100, 80, 40],
  "seconds": 20,
  "code": "const [r,g,b] = rgb(110,110); state.n = (state.n || 0) + 1; return {report: [state.n, r, g, b]};"
}
```

Use `list` to read results. Use `pause`, `resume` or `stop` with a name, or `stop_all`. Each process receives the requested crop, a timestamp and its own state. The JS runtime exposes no native system APIs. All proposed clicks and key presses still go through Freefall’s command checks. Treat generated code as untrusted. A subprocess alone is not an OS sandbox.

## Validation before proposing changes

1. Reproduce the issue against current upstream. Run the same case after the change.
2. Run the project’s CI targets in CONTRIBUTING.md. Verify packaging, permissions, disconnect cleanup, and a real macOS test with synthetic targets.
3. Compare fixed timing, pixel feedback and a future decision-model adapter on identical scenes. Record capture-to-action latency, accuracy, dropped frames, CPU use and cost. Include slow and missing model responses.
4. Consider a small library of tested pixel, timing and tracking helpers. Route ambiguous observations to a fast decision model only when needed. Expire stale decisions and enforce a per-task budget before enabling network calls.

The JS monitor currently uses local pixels. The decision-model adapter and helper library are proposals. The monitor experiment and the planner changes should be reviewed separately from small input-state fixes.
