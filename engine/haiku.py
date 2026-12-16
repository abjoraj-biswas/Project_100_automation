"""One small, independent `claude -p --model haiku` call (no tools, no MCP servers, no project settings, run from an
empty temp folder so it sees no CLAUDE.md): used by the story ledger's similarity judge (engine/history.py) and the
story verification gate (engine/story_verify.py). The answer must be one JSON object.

    from engine.haiku import ask_json
    data, cost, err = ask_json(system, prompt)
"""
import json, os, re, subprocess, tempfile, time

MODEL = os.environ.get("STORY_VERIFY_MODEL", "haiku")


def _parse(text):
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", (text or "").strip())
    i, j = t.find("{"), t.rfind("}")
    return json.loads(t[i:j + 1])


def ask_json(system, prompt, model=MODEL, timeout=240):
    """-> (dict or None, cost_usd, error or None)"""
    cmd = ["claude", "-p", prompt, "--model", model, "--max-turns", "2", "--tools", "",
           "--strict-mcp-config", "--mcp-config", '{"mcpServers": {}}', "--setting-sources", "",
           "--system-prompt", system, "--output-format", "json", "--no-session-persistence"]
    env = dict(os.environ, CLAUDE_CODE_DISABLE_AUTO_MEMORY="1")
    t0 = time.time()
    with tempfile.TemporaryDirectory() as empty:
        try:
            r = subprocess.run(cmd, cwd=empty, env=env, capture_output=True, text=True, timeout=timeout)
        except (OSError, subprocess.TimeoutExpired) as e:
            return None, 0.0, f"claude did not run: {e}"
    try:
        res = json.loads(r.stdout)
        cost = float(res.get("total_cost_usd") or 0.0)
    except ValueError:
        return None, 0.0, f"unreadable answer: {(r.stdout or r.stderr)[-300:]}"
    try:
        return _parse(res.get("result") or ""), round(cost, 5), None
    except (ValueError, TypeError) as e:
        return None, round(cost, 5), f"no JSON in the answer ({type(e).__name__}): {(res.get('result') or '')[:200]}"
    finally:
        pass


def ask_json_image(system, prompt, image_path, model=MODEL, timeout=300):
    """Like ask_json, but the model also LOOKS at one image: the image is copied into the empty temp folder and the
    only tool allowed is Read (on that folder). -> (dict or None, cost_usd, error or None)"""
    import shutil
    env = dict(os.environ, CLAUDE_CODE_DISABLE_AUTO_MEMORY="1")
    with tempfile.TemporaryDirectory() as empty:
        name = "frames" + os.path.splitext(image_path)[1]
        shutil.copy2(image_path, os.path.join(empty, name))
        cmd = ["claude", "-p", f"First Read the image ./{name} (it is in the current folder). Then: {prompt}",
               "--model", model, "--max-turns", "3", "--tools", "Read", "--allowedTools", "Read",
               "--strict-mcp-config", "--mcp-config", '{"mcpServers": {}}', "--setting-sources", "",
               "--system-prompt", system, "--output-format", "json", "--no-session-persistence"]
        try:
            r = subprocess.run(cmd, cwd=empty, env=env, capture_output=True, text=True, timeout=timeout)
        except (OSError, subprocess.TimeoutExpired) as e:
            return None, 0.0, f"claude did not run: {e}"
    try:
        res = json.loads(r.stdout)
        cost = float(res.get("total_cost_usd") or 0.0)
    except ValueError:
        return None, 0.0, f"unreadable answer: {(r.stdout or r.stderr)[-300:]}"
    try:
        return _parse(res.get("result") or ""), round(cost, 5), None
    except (ValueError, TypeError) as e:
        return None, round(cost, 5), f"no JSON in the answer ({type(e).__name__}): {(res.get('result') or '')[:200]}"
