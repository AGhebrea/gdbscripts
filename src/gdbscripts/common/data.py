import gdb

# look at C operator precedence
class srep:
    value: str = ""

    def __init__(self, string):
        self.value = str(string)

    def access(self, string):
        self.value = f"{self.value}.{string}"
        return self

    def dereferenceAccess(self, string):
        self.value = f"{self.value}->{string}"
        return self
    
    def dereference(self):
        self.value = f"(*{self.value})"
        return self

    def reference(self):
        self.value = f"(&{self.value})"
        return self

    def cast(self, string):
        self.value = f"(({string}){self.value})"
        return self

    def offset(self, argument):
        self.value = f"({self.value}+{string})"
        return self
    
    def index(self, index):
        self.value = f"{self.value}[{index}]"
        return self

    def call(self, *args):
        sl = "("
        length = len(args)
        if(length == 1):
            sl += f"{args[0]}"
        else:
            sl += f"{args[0]}"
            for i in range(length - 1):
                sl += f", {args[i+1]}"
        sl += ")"
        self.value = f"{self.value}{sl}"
        return self

    # different symbols for clarity but they do the same thing.
    def argtypelist(self, *args):
        return self.call(*args)

    def parseeval(self):
        return gdb.parse_and_eval(self.value)
    
    def execprint(self):
        gdb.execute(f"p {self.value}")
    
    def execstring(self):
        return gdb.execute(f"p {self.value}", to_string = True)

    def __str__(self):
        return self.value
    
    def __repr__(self):
        return self.value