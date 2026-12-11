import importlib
import pkgutil

from .base import REGISTRY, Panel, register  # noqa: F401

# Import every module in this package so @register runs.
for _m in pkgutil.iter_modules(__path__):
    if _m.name != "base":
        importlib.import_module(f"{__name__}.{_m.name}")
