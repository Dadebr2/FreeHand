"""Compare the checked out agent to the Microsoft revision integrated into this branch."""
import ast
from pathlib import Path
import subprocess
import sys

# Reviewed Windows exceptions are the exact pair of definitions, never a list of ignored method names.
MICROSOFT = "67a968330f376e5b3791e2778caf27cd908c5781"
WINDOWS = "06615539bd3e713e82aab0c04d712f620329f5e0"
ROOT = Path(__file__).resolve().parents[2]
PACKAGE = "src/freehand"
SESSION = {"context_block", "environment", "skills", "_model_invocation", "INTERACTIVE_NOTE", "DISPLAY_NOTE"}


def source(ref, name):
    path = f"{PACKAGE}/{name}"
    if ref is None:
        return (ROOT / path).read_bytes().replace(b"\r\n", b"\n")
    return subprocess.check_output(["git", "show", f"{ref}:{path}"], cwd=ROOT)


def definitions(data, session=False):
    tree = ast.parse(data)
    result = {}

    def collect(nodes, prefix=""):
        keep = []
        for node in nodes:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                key = prefix + node.name
            elif isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                key = prefix + node.targets[0].id
                if key == "VERSION" and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                    continue
            else:
                if isinstance(node, ast.ClassDef):
                    node.body = collect(node.body, prefix + node.name + ".")
                keep.append(node)
                continue
            if session and key not in SESSION:
                continue
            if key in result:
                raise ValueError(f"Duplicate definition {key}")
            result[key] = ast.dump(node)
        return keep

    tree.body = collect(tree.body)
    if not session:
        result["<module>"] = ast.dump(tree)
    return result


def drift(upstream, current, original, port):
    for key in sorted(upstream.keys() | current.keys()):
        pair = upstream.get(key), current.get(key)
        if pair[0] != pair[1] and pair != (original.get(key), port.get(key)):
            yield key


def verify(ref):
    errors = []
    for name in ("prompt.md", "runtime/progress.py", "runtime/compaction.py"):
        if source(ref, name) != source(None, name):
            errors.append(name)
    for name in ("runtime/agent.py", "session.py"):
        inputs = [definitions(source(rev, name), session=name == "session.py")
                  for rev in (ref, None, MICROSOFT, WINDOWS)]
        errors.extend(f"{name} {key}" for key in drift(*inputs))
    if errors:
        raise SystemExit("Core review required against " + ref + "\n" + "\n".join(errors))
    print(f"Core matches {ref} with reviewed Windows differences from {WINDOWS}.")


if __name__ == "__main__":
    verify(sys.argv[1])
