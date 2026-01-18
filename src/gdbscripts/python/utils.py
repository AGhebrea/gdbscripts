import gdb
import gdbscripts.common.utils as utils
import gdbscripts.common.data as data

# TODO: set refcount to 0 after copying string ?
def get_py_object_string(address):
    sa = ( data.srep("PyObject_Str")
        .call(address)
    ).parseeval()
    s = gdb.execute(f"x/s {sa}+0x28", to_string=True)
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
        return (data.srep(frame_addr)
            .cast("struct _PyInterpreterFrame *")
            .dereferenceAccess("localsplus")
            .index(index)
        ).parseeval()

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
            return ""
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
        return (filename_str, funcname_str, arguments_str)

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
                print(f"{chunk[i][0]}: {chunk[i][1]}\n{chunk[i][2]}")
        pass
