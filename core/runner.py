"""Shared step runner: logs every agent step and retries a failed agent once."""

def step(state, name, fn, retries=1):
    last = None
    for attempt in range(retries + 1):
        try:
            state["log"].append(f"[{name}] {fn(state)}")
            return
        except Exception as e:
            last = e
            state["log"].append(f"[{name}] error (attempt {attempt + 1}): {e}")
    raise RuntimeError(f"{name} agent failed: {last}") from last
