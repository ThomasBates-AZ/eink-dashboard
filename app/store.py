"""Small JSON-file store in the data volume, for things edited from the web UI."""
import json
import threading
import uuid
from pathlib import Path

from .settings import DATA_DIR

_lock = threading.Lock()


class JsonStore:
    def __init__(self, name, default):
        self.path = Path(DATA_DIR) / name
        self.default = default

    def read(self):
        with _lock:
            if not self.path.exists():
                return json.loads(json.dumps(self.default))
            return json.loads(self.path.read_text())

    def write(self, value):
        with _lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(value, indent=2, default=str))
            tmp.replace(self.path)


devices = JsonStore("devices.json", {})


def new_id():
    return uuid.uuid4().hex[:8]

from .settings import defaults as _defaults, merge as _merge, migrate as _migrate  # noqa: E402

_settings_file = JsonStore("settings.json", None)


def load_settings():
    raw = _settings_file.read()
    if raw is None:
        s = _defaults()
        _settings_file.write(s)
        return s
    return _merge(_defaults(), _migrate(raw))


def save_settings(s):
    _settings_file.write(s)
