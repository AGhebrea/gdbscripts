import gdb
import gdbscripts.common.utils as utils
import gdbscripts.common.data as data
import gdbscripts.python.aux as aux

set_current_exception_enabled = True

# TODO: set refcount to 0 after copying string ?
def set_current_exception(tstate, value):
    tstate_current_exception = ( data.srep(tstate)
        .cast("PyThreadState*")
        .dereferenceAccess("current_exception")
    )
    gdb.execute(f"set {tstate_current_exception} = {value}")

def get_current_exception(tstate):
    return (data.srep(tstate)
        .cast("PyThreadState*")
        .dereferenceAccess("current_exception")
    ).parseeval()

# two special cases, 0x3FFFFFFF and 0xFFFFFFFF ob_refcnt means that the obj is immortal.
# we also need to add obj refs to &tstate->interp->gc; if we want GC to work on them
# Reading material:
# https://github.com/python/cpython/blob/6cb20a219a860eaf687b2d968b41c480c7461909/Include/internal/pycore_gc.h#L282
# https://github.com/python/cpython/blob/6cb20a219a860eaf687b2d968b41c480c7461909/Python/gc.c#L1360
# 
def decrement_ob_refcnt(ob_addr):
    expr = (data.srep(ob_addr)
        .cast("Py_ssize_t*")
        .dereference()
    )
    ob_ref = expr.parseeval()
    if ( ob_ref == 0 
        or ob_ref == 0xFFFFFFFF
        or ob_ref == 0x3FFFFFFF):
        return
    # print(f"[DEBUG]: ob_ref: {ob_ref}\ns:{s}\nframe:{tstate_str}\n")
    utils.set_mem(expr, ob_ref - 1)
    pass

# either set refcnt to 0 or call _Py_Dealloc after
def get_py_object_string(address):
    tstate_str = utils.get_from_backtrace("_PyEval_EvalFrame", "tstate")
    exc_object_address = get_current_exception(tstate_str)
    if set_current_exception_enabled:
        set_current_exception(tstate_str, 0)
    sa = str(( data.srep("PyObject_Str")
        .call(address)
    ).parseeval()).split(" ")[0]
    s = gdb.execute(f"x/s {sa}+0x28", to_string=True)
    # TODO: commented out, see function plate comment
    # decrement_ob_refcnt(sa)
    if set_current_exception_enabled:
        set_current_exception(tstate_str, exc_object_address)
    # Strip gdb additions
    i = s.find("\"")
    s = s[i+1:-2]
    return s

# TODO: print locals as well, for that we need to call the repr function and figure out how to clean up the object 
# after printing
class pybtrace(gdb.Command):
    chunk_list = None

    def __init__(self):
        super().__init__("pybtrace", gdb.COMMAND_USER, gdb.COMPLETE_NONE, False)

    def raiseError(self):
        raise Exception("could not find tstate automatically. TODO: add possibility to supply address for tstate manually");

    def get_frame_size(self, frame_addr):
        framesize_fmt = ( data.srep(frame_addr)
            .cast("_PyInterpreterFrame *")
            .dereferenceAccess("f_funcobj")
            .cast("PyFunctionObject*")
            .dereferenceAccess("func_code")
            .cast("PyCodeObject*")
            .dereferenceAccess("co_framesize")
        )
        framesize = framesize_fmt.parseeval()
        return framesize

    def get_local_address_helper(self, frame_addr, index):
        v = (data.srep(frame_addr)
            .cast("struct _PyInterpreterFrame *")
            .dereferenceAccess("localsplus")
            .index(index)
        ).parseeval()
        # normalize to be just address:
        v = str(v).split(" ")[0]
        return v

    def get_locals_plus_names_helper(self, frame_addr):
        localsplusnames = (data.srep(frame_addr)
            .cast("struct _PyInterpreterFrame *")
            .dereferenceAccess("f_funcobj")
            .cast("PyFunctionObject*")
            .dereferenceAccess("func_code")
            .cast("PyCodeObject*")
            .dereferenceAccess("co_localsplusnames")
        ).parseeval()
        # Sanity checks:
        s = get_py_object_string(localsplusnames)
        if(s[0] != '(' or s[-1] != ')'):
            MSG = f"String for obj {localsplusnames} seems to be mangled: {s}"
            raise ValueError(MSG)
        # Normalize entries
        s = "".join(s[1:-1].split()).replace("'","")
        return s.split(',')

    def get_arguments_with_values(self, frame_addr):
        argcount = (data.srep(frame_addr)
            .cast("struct _PyInterpreterFrame *")
            .dereferenceAccess("f_funcobj")
            .cast("PyFunctionObject*")
            .dereferenceAccess("func_code")
            .cast("PyCodeObject*")
            .dereferenceAccess("co_argcount")
        ).parseeval()
        if(argcount == 0):
            return None
        s = ""
        localnames = self.get_locals_plus_names_helper(frame_addr)
        for i in range(argcount):
            ln = self.get_local_address_helper(frame_addr, i)
            lns = get_py_object_string(ln)
            s += f"\t{localnames[i]}: {lns}\n"
        return s

    def get_file_func(self, frame_addr):
        filename_addr = int(( data.srep(frame_addr)
            .cast("struct _PyInterpreterFrame *")
            .dereferenceAccess("f_executable")
            .cast("PyCodeObject*")
            .dereferenceAccess("co_filename")
        ).parseeval())
        filename_str = gdb.execute(f"x/s {filename_addr} + 0x28", to_string=True)
        funcname_addr = int((data.srep(frame_addr)
            .cast("struct _PyInterpreterFrame *")
            .dereferenceAccess("f_funcobj")
            .cast("PyFunctionObject*")
            .dereferenceAccess("func_name")
        ).parseeval())
        funcname_str = gdb.execute(f"x/s {funcname_addr} + 0x28", to_string=True)
        filename_str = filename_str.split("\"")[1]
        funcname_str = funcname_str.split("\"")[1]
        arguments_str = self.get_arguments_with_values(frame_addr)
        return (filename_str, funcname_str, frame_addr, arguments_str)

    def parse_chunk(self, chunk_addr, top_addr):
        ptr = int(chunk_addr) + 0x20
        chunk = []
        while(ptr < top_addr):
            framesize = self.get_frame_size(ptr)
            file_func_arguments = self.get_file_func(ptr)
            chunk.append(file_func_arguments)
            ptr += framesize * 8
        return chunk

    def invoke(self, arg, from_tty):
        tstate_str = utils.get_from_backtrace("_PyEval_EvalFrame", "tstate")
        if tstate_str == None:
            print("No python frame.")
            return
        self.chunk_list = []
        while(True):
            datastack_chunk_addr = ( data.srep(tstate_str)
                .cast("PyThreadState *")
                .dereferenceAccess("datastack_chunk")
            ).parseeval()
            datastack_top_addr = ( data.srep(tstate_str)
                .cast("PyThreadState *")
                .dereferenceAccess("datastack_top")
            ).parseeval()
            chunk = self.parse_chunk(datastack_chunk_addr, datastack_top_addr)
            self.chunk_list.append(chunk)
            datastack_previous = (data.srep(datastack_chunk_addr)
                .cast("_PyStackChunk*")
                .dereferenceAccess("previous")
            ).parseeval()
            if(datastack_previous == 0):
                break;
            print("TODO: first time seeing previous chunk link. Validate code correctness!")
        self.printChunkList();

    def printChunkList(self):
        # the self.chunk_list is printed in order. each list inside chunk_list, is printed backwards.
        for chunk in self.chunk_list:
            for i in range(len(chunk) - 1, 0, -1):
                if (chunk[i][3] == None):
                    print(f"{chunk[i][0]}: {chunk[i][1]} (frame= {hex(chunk[i][2])})")
                else:
                    # chunk[i][3] already has a trailing newline
                    print(f"{chunk[i][0]}: {chunk[i][1]} (frame= {hex(chunk[i][2])})\n{chunk[i][3]}", end="")

class pyframe(gdb.Command):
    def __init__(self):
        super().__init__("pyframe", gdb.COMMAND_USER, gdb.COMPLETE_NONE, False)

    def invoke(self, arg, from_tty):
        arg = int(arg, 16)
        ( data.srep(arg)
            .cast("struct _PyInterpreterFrame *")
            .dereference()
        ).execprint()

class pyobject(gdb.Command):
    def __init__(self):
        super().__init__("pyobject", gdb.COMMAND_USER, gdb.COMPLETE_NONE, False)

    def invoke(self, arg, from_tty):
        arg = int(arg, 16)
        ( data.srep(arg)
            .cast("PyObject *")
            .dereference()
        ).execprint()

class pycode(gdb.Command):
    def __init__(self):
        super().__init__("pycode", gdb.COMMAND_USER, gdb.COMPLETE_NONE, False)

    def invoke(self, arg, from_tty):
        arg = int(arg, 16)
        ( data.srep(arg)
            .cast("PyCodeObject *")
            .dereference()
        ).execprint()

class pyfunc(gdb.Command):
    def __init__(self):
        super().__init__("pyfunc", gdb.COMMAND_USER, gdb.COMPLETE_NONE, False)

    def invoke(self, arg, from_tty):
        arg = int(arg, 16)
        ( data.srep(arg)
            .cast("PyFunctionObject *")
            .dereference()
        ).execprint()

class pystring(gdb.Command):
    def __init__(self):
        super().__init__("pystring", gdb.COMMAND_USER, gdb.COMPLETE_NONE, False)

    def invoke(self, arg, from_tty):
        arg = int(arg, 16)
        print(get_py_object_string(arg))

# FIXME: this particular command, if active will make the hot reload not work properly because the breakpoint will remain active.
# Also quite a hack because it takes the tstate from the stack trace and does not keep count of other threads.
# TODO: can you get a list of tstates ?
class pybreakf(gdb.Command):
    breakpoints = []
    internal_bp_1 = None
    internal_bp_2 = None

    def __init__(self):
        super().__init__("pybreakf", gdb.COMMAND_USER, gdb.COMPLETE_NONE, False)

    def get_tstate_current_frame_addr(self):
        tstate = utils.get_from_backtrace("_PyEval_EvalFrame", "tstate")
        tstate_current_frame = (data.srep(tstate)
            .cast("PyThreadState *")
            .access("current_frame")
            .reference()
        ).parseeval()
        return tstate_current_frame

    def invoke(self, arg, from_tty):
        l = arg.split(" ")
        command = aux.pybreakcommands_type(l[0])
        if command == aux.pybreakcommands_type.UNKOWN:
            print(f"pybreakf: Unknown command {l[0]}.")
            return
        if command == aux.pybreakcommands_type.SHOW:
            print(f"pybreakf: {self.breakpoints}")
            return
        function_name = l[1]
        if command == aux.pybreakcommands_type.ADD:
            if function_name not in self.breakpoints:
                self.breakpoints.append(function_name)
            else:
                print(f"pybreakf: breakpoint already at {function_name}")
        else:
            try:
                self.breakpoints.remove(function_name)
            except ValueError:
                print(f"pybreakf: {function_name} not in breakpoint list")
        
        if len(self.breakpoints) == 0:
            if self.internal_bp.is_valid():
                self.internal_bp.delete()
            self.internal_bp = None
        else:
            tstate_current_frame_addr = self.get_tstate_current_frame_addr()
            self.internal_bp = aux.Breakpoint_PyEval_EvalFrame(tstate_current_frame_addr, self.breakpoints)

pybtrace()
pyframe()
pyobject()
pycode()
pyfunc()
pystring()
pybreakf()