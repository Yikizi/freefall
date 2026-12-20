"""One private QuickJS context. Only JSON and a cropped RGB buffer cross the pipe."""

import json
import sys

import quickjs


def main():
    ctx = quickjs.Context()
    ctx.set_memory_limit(16 * 1024 * 1024)
    ctx.set_max_stack_size(256 * 1024)
    ctx.set_time_limit(0.025)
    source = json.loads(sys.stdin.readline())
    tick = ctx.eval(
        """(() => {
        'use strict';
        const state = {};
        const run = (state, now, rgb) => {\n"""
        + source
        + """\n};
        return (now,x,y,w,h,raw) => {
            const rgb = (px,py) => {
                const i = Math.floor(px)-x, j = Math.floor(py)-y;
                if (!(i>=0 && j>=0 && i<w && j<h)) throw Error('pixel outside region');
                const n = (j*w+i)*6;
                return [0,2,4].map(d=>parseInt(raw.slice(n+d,n+d+2),16));
            };
            return JSON.stringify(run(state, now, rgb) ?? {});
        };
    })()"""
    )
    print("ready", flush=True)
    for line in sys.stdin:
        result = tick(*json.loads(line))
        if not isinstance(result, str) or len(result.encode()) > 4096:
            raise ValueError("invalid result")
        print(result, flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(json.dumps({"error": str(exc)[:240]}), flush=True)
