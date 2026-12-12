"""Switch an existing T3 Local ACP provider to the installed Windows Freehand launcher."""

import argparse
import codecs
import json
import os
from pathlib import Path
import re
import stat
import tempfile


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("settings.json contains duplicate keys")
    return result


def reject_constant(_value):
    raise ValueError("settings.json contains a non-JSON number")


def member_spans(text, start):
    """Locate values in one object of an already validated JSON document."""
    decode = json.JSONDecoder().raw_decode
    whitespace = re.compile(r"[ \t\r\n]*")

    def skip(index):
        return whitespace.match(text, index).end()

    spans = {}
    index = skip(start + 1)
    while text[index] != "}":
        key, end = decode(text, index)
        start = skip(skip(end) + 1)
        _, end = decode(text, start)
        spans[key] = (start, end)
        index = skip(end)
        if text[index] == ",":
            index = skip(index + 1)
    return spans


def migrated_bytes(raw, provider_id, launcher):
    bom = codecs.BOM_UTF8 if raw.startswith(codecs.BOM_UTF8) else b""
    text = raw[len(bom):].decode("utf-8")
    root = json.loads(text, object_pairs_hook=unique_object, parse_constant=reject_constant)
    providers = root.get("providerInstances") if isinstance(root, dict) else None
    provider = providers.get(provider_id) if isinstance(providers, dict) else None
    config = provider.get("config") if isinstance(provider, dict) else None
    if not isinstance(config, dict) or provider.get("driver") != "acpRegistry" or config.get("source") != "local":
        raise ValueError("the requested provider must already exist and use a Local ACP command")
    current = config.get("commandPath")
    args = config.get("commandArgs")
    if not isinstance(current, str) or not current or not isinstance(args, list) or not all(
        isinstance(arg, str) for arg in args
    ):
        raise ValueError("the provider must have a commandPath string and a commandArgs array of strings")

    replacements = {}
    if current != str(launcher):
        replacements["commandPath"] = json.dumps(str(launcher), ensure_ascii=False)
    if args:
        replacements["commandArgs"] = "[]"
    if not replacements:
        return raw

    spans = member_spans(text, len(text) - len(text.lstrip(" \t\r\n")))
    for key in ("providerInstances", provider_id, "config"):
        spans = member_spans(text, spans[key][0])
    edits = [(spans[key], value) for key, value in replacements.items()]
    for (start, end), value in sorted(edits, reverse=True):
        text = text[:start] + value + text[end:]
    return bom + text.encode("utf-8")


def read_settings(path):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or (
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    ):
        raise ValueError("settings.json must be a regular file, without a symlink or reparse point")
    return path.read_bytes()


def write_copy(directory, prefix, suffix, contents):
    with tempfile.NamedTemporaryFile(dir=directory, prefix=prefix, suffix=suffix, delete=False) as stream:
        path = Path(stream.name)
        try:
            stream.write(contents)
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            stream.close()
            path.unlink(missing_ok=True)
            raise
    return path


def migrate(settings, install_dir, provider_id, dry_run):
    bundle = install_dir.resolve(strict=True) / "resources" / "freehand"
    launcher = bundle / "freehand-acp.exe"
    if not launcher.is_file() or not launcher.with_name("freehand.exe").is_file():
        raise ValueError(f"installed freehand-acp.exe and freehand.exe are required in {bundle}")

    raw = read_settings(settings)
    updated = migrated_bytes(raw, provider_id, launcher)
    if updated == raw:
        print(f"Already configured: {launcher}")
        return
    if dry_run:
        print(f"Would set commandPath to {launcher} and clear commandArgs if needed. No files written.")
        return

    backup = write_copy(settings.parent, f"{settings.name}.pre-freehand-", ".bak", raw)
    print(f"Backup: {backup}", flush=True)
    staged = write_copy(settings.parent, f".{settings.name}.freehand-", ".tmp", updated)
    try:
        if read_settings(settings) != raw:
            raise ValueError("settings.json changed during migration; close T3 and retry")
        os.replace(staged, settings)
    finally:
        staged.unlink(missing_ok=True)
    print(f"Configured: {launcher}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--settings", required=True, type=Path, help="path to T3 userdata/settings.json")
    parser.add_argument("--install-dir", required=True, type=Path, help="Freehand installation directory")
    parser.add_argument("--provider-id", default="acpRegistry_freehand", help="existing T3 provider ID")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="validate and show the change without writing")
    mode.add_argument("--apply", action="store_true", help="back up settings.json and apply the change")
    options = parser.parse_args()
    try:
        migrate(options.settings.absolute(), options.install_dir, options.provider_id, options.dry_run)
    except (OSError, ValueError, RecursionError) as error:
        parser.exit(1, f"Migration failed: {error}\n")


if __name__ == "__main__":
    main()
