import importlib.util
from importlib.machinery import SourcelessFileLoader

path = "__pycache__/test_documentation_impact_mapper.cpython-314-pytest-9.2.0.pyc"
loader = SourcelessFileLoader("recovered_mapper_tests", path)
spec = importlib.util.spec_from_loader(loader.name, loader)
module = importlib.util.module_from_spec(spec)
loader.exec_module(module)
globals().update({name: getattr(module, name) for name in dir(module) if not name.startswith("__")})
for name, obj in list(globals().items()):
    if callable(obj) and getattr(obj, "__module__", None) == module.__name__:
        obj.__module__ = __name__
