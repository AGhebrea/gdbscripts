import importlib
import gdb
import gdbscripts.python.utils

# FIXME: this runs initializers twice
importlib.reload(gdbscripts.python.utils)