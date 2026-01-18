import os
import pkgutil
import importlib
from pathlib import Path

# HACK to import everything at once.
# def canonicalize(base, path, module):
#     idx = path.find(base)
#     if idx == -1:
#         MSG = f"base ({base}) not found in path ({path})"
#         raise ValueError(MSG)
#     s = path[idx+len(base):]
#     s = s.replace("/", ".")
#     s = f"{s}.{module}"
#     return s
# __path__ = pkgutil.extend_path(__path__, __name__)
# _parent_path = os.path.dirname(__file__)
# l = [_parent_path]
# while(len(l) != 0):
#     pat = l.pop()
#     for importer, modname, ispkg in pkgutil.iter_modules([pat]):
#         if(ispkg):
#             l.append(str(Path(importer.path) / modname))
#         if modname == "__init__":
#             continue
#         module_to_load = f"{__name__}{canonicalize(_parent_path, pat, modname)}"
#         try:
#             imported_module = importlib.import_module(module_to_load)
#             globals()[modname] = imported_module
#         except Exception as e:
#             print(f"Warning: Could not automatically load submodule '{modname}': {e}")