"""Run the supervisor without a console; capture Python and subprocess diagnostics."""
import os
import sys
import traceback
from pathlib import Path

state = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "RuthVideoIA"
state.mkdir(parents=True, exist_ok=True)
with (state / "launcher.log").open("a", encoding="utf-8", buffering=1) as log:
    sys.stdout = sys.stderr = log
    # Redirect native stdout/stderr where possible; hide FFmpeg console windows.
    import subprocess
    original = subprocess.Popen
    class HiddenPopen(original):
        def __init__(self, *args, **kwargs):
            kwargs["creationflags"] = kwargs.get("creationflags", 0) | subprocess.CREATE_NO_WINDOW
            if kwargs.get("stdout") is None:
                kwargs["stdout"] = log
            if kwargs.get("stderr") is None:
                kwargs["stderr"] = log
            super().__init__(*args, **kwargs)
    subprocess.Popen = HiddenPopen
    try:
        from monitor_pro import main
        sys.exit(main())
    except Exception:
        traceback.print_exc(file=log)
        sys.exit(1)
