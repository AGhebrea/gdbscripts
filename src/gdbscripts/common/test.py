import gdb
import gdbscripts.common.data as data
import gdbscripts.common.utils as utils
import gdbscripts.python.utils

class testcommand(gdb.Command):
    def __init__(self):
        super().__init__("test", gdb.COMMAND_USER, gdb.COMPLETE_NONE, False)

    def invoke(self, arg, from_tty):
        # 0x7ffff7b59250
        while(True):
            gdbscripts.python.utils.get_py_object_string(0x7ffff7b59250)