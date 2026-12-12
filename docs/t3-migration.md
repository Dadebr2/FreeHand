# Migrate an existing T3 provider to Freehand on Windows

Install Freehand Community for Windows, then fully exit T3 Code, including any background instance that can save
settings. From the root of this checkout, run the helper with Python 3.10 or newer. Use the directory where you
installed Freehand; the example path below is for a per-user installation.

~~~powershell
$t3Settings = Join-Path $env:USERPROFILE '.t3\userdata\settings.json'
$freehandInstall = Join-Path $env:LOCALAPPDATA 'Programs\Freehand Community'
python .\desktop\scripts\migrate-t3.py --settings "$t3Settings" --install-dir "$freehandInstall" --dry-run
~~~

The script checks for `resources\freehand\freehand-acp.exe` and its sibling `freehand.exe`. It previews the
change without writing any file or running the executables. It uses the existing `acpRegistry_freehand` provider;
if your Freehand provider uses a different ID, add `--provider-id '<id>'` to both invocations. The entry must
already use **Local ACP command**.

With T3 still closed, apply the change:

~~~powershell
python .\desktop\scripts\migrate-t3.py --settings "$t3Settings" --install-dir "$freehandInstall" --apply
~~~

The script saves a byte-for-byte `settings.json.pre-freehand-*.bak` beside `settings.json` and prints its exact
path. It replaces `commandPath` with the absolute launcher path and clears `commandArgs`. Every other byte stays
the same, including the provider ID, enabled state, models, environment and other settings. If the entry is
already configured, it leaves the file alone and creates no backup. The backup contains your complete settings;
keep it private.

Reopen T3 and start a new conversation using the existing Freehand provider. The launcher uses `FREEHAND_HOME`
from its environment when set; otherwise it can use the existing `.t3\tools\freehand-native-profile` directory or
junction. The migration leaves that directory and the former launcher in place.

To roll back immediately, close T3 again and copy the exact backup printed by the script over `settings.json`:

~~~powershell
Copy-Item -LiteralPath 'C:\path\to\settings.json.pre-freehand-EXAMPLE.bak' -Destination $t3Settings -Force
~~~

Restoring the whole file also rolls back any T3 settings changed since the migration. To retain later changes,
use the backup to restore only the provider's former command and arguments in T3.
