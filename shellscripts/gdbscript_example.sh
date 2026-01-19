set debuginfod enabled on
set breakpoint pending on
set gdb-workaround-stop-event 2
define ss
    source /home/alex/software/projects/var/pybtrace_print_args/scripts/debug_commands.py
    source /home/alex/software/projects/gdbscripts/bootstrap.py
end
ss
set args ./test.py

# b PyObject_Str
# b PyObject_Repr

# b abort
b _PyEval_EvalFrame
commands $bpnum
    del break $bpnum
    # current_exception
    watch *0x555555b55010 if ( \
        *(PyObject **)0x555555b55010 == 0x7ffff7b95450 \
    )
    pybreakf add l1
    pi gdb.execute("continue")
end