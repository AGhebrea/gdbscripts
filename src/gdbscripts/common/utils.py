import gdb
import re

def get_output_radix():
    tmp = gdb.execute("show output-radix", to_string=True)
    regexpr = r"Default output radix for printing of values is (\d+)"
    return re.match(regexpr, tmp).group(1)

def set_output_radix(value):
    gdb.execute(f"set output-radix {value}", to_string=True)

def get_from_backtrace(function, argument):
    prev_output_radix = get_output_radix()
    if(prev_output_radix != 16):
        set_output_radix(16)
    btrace = gdb.execute("where", to_string=True)
    if(prev_output_radix != 16):
        set_output_radix(prev_output_radix)
    regexpr = rf"{function} \s*\(.*{argument}([^=]*)=((0x[abcdefABCDEF0-9]+)|<optimized out>)"
    m = re.search(regexpr, btrace)
    if m == None:
        return None
    address = m.group(2)
    return address

def set_mem(expression, value):
    gdb.execute(f"set {expression} = {value}")