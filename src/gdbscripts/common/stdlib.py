import gdb
from gdbscripts.common.data import srep

def malloc(string):
    return ( srep("malloc")
        .call( srep("sizeof")
            .call(string)
        )
        .cast("void*")
    ).parseeval()

def free(string):
    ( srep("free")
        .call(string)
        .cast("void")
    ).parseeval()