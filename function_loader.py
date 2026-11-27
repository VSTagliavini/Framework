import importlib.util
import inspect
from pathlib import Path

def LoadFunctions(path):
    path = Path(path).resolve()
    spec = importlib.util.spec_from_file_location(f"{path.stem}_{id(path)}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return {
        name: function
        for name, function in inspect.getmembers(module, inspect.isfunction)
        if function.__module__ == module.__name__
    }