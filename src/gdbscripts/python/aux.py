import gdb
import gdbscripts.common.data as data
import gdbscripts.python.utils
from enum import Enum

class pybreakcommands_type(Enum):
    UNKOWN = None
    ADD = "add"
    DEL = "del"
    SHOW = "show"

    def __repr__(self):
        return self.name
    
    def __str__(self):
        return self.__repr__()

    def _missing_(val):
        return pybreakcommands_type(None)

class Breakpoint_PyEval_EvalFrame(gdb.Breakpoint):
    def __init__(self, addr, arglist):
        self.addr = addr
        self.breakpoints = arglist
        # BP_WATCHPOINT or BP_HARDWARE_WATCHPOINT
        super().__init__(f"*{hex(addr)}", gdb.BP_WATCHPOINT)

    # FIXME: does not distinguish from moduleA.main and moduleB.main
    # also, quite slow. slower than the pydebug module. Could we use that ?
    def stop(self):
        frame = (data.srep(self.addr)
            .cast("struct _PyInterpreterFrame **")
            .dereference()
        ).parseeval()
        if frame == 0:
            return False
        frame_executable = (data.srep(frame)
            .cast("struct _PyInterpreterFrame *")
            .dereferenceAccess("f_executable")
        ).parseeval()
        frame_executable_str = gdbscripts.python.utils.get_py_object_string(frame_executable)
        # If f_executable == Py_None then it is default frame and we don't care.
        if(frame_executable_str == "None"):
            return False
        func_name = gdbscripts.python.utils.get_py_object_string((data.srep(frame)
            .cast("struct _PyInterpreterFrame *")
            .dereferenceAccess("f_funcobj")
            .cast("PyFunctionObject*")
            .dereferenceAccess("func_name")
        ).parseeval())
        # f = open("/tmp/testfile.txt", "a+")
        # print(func_name, file=f)
        # f.close()
        return func_name in self.breakpoints