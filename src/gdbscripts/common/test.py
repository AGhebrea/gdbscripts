import gdb
import gdbscripts.common.data as data
import gdbscripts.common.utils as utils

class testcommand(gdb.Command):
    def __init__(self):
        super().__init__("test", gdb.COMMAND_USER, gdb.COMPLETE_NONE, False)

    def invoke(self, arg, from_tty):
        pass