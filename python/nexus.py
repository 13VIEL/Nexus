"""NEXUS Omega from Python 3.8 or later, 64-bit. No other packages are needed.

    import nexus
    with nexus.open(r"C:\\path\\program.exe") as p:
        for f in p.functions():
            print(hex(f["address"]), f["name"])
        print(p.decompile(p.find("main"))["text"])

Opening a file only reads it. Debugging (Program.debugger) runs the real program.
Scripts started from the workstation use nexus.current(), nexus.cursor() and nexus.show().
"""
import ctypes as _c
import json as _json
import os as _os

_here = _os.path.dirname(_os.path.abspath(__file__))


def _load():
    for folder in (_os.environ.get("NEXUS_API_DIR"), _here, _os.path.dirname(_here)):
        path = folder and _os.path.join(folder, "nexus_api.dll")
        if path and _os.path.isfile(path):
            return _c.CDLL(path)
    raise OSError("nexus_api.dll was not found beside nexus.py or in the folder above it")


_dll = _load()
_u64, _s, _p = _c.c_uint64, _c.c_char_p, _c.c_void_p
for _name, _result, _args in (
    ("nx_api_version", _c.c_int, []),
    ("nx_last_error", _s, []),
    ("nx_open", _p, [_s]),
    ("nx_close", None, [_p]),
    ("nx_query", _s, [_p, _s, _u64, _u64, _s]),
    ("nx_read", _c.c_size_t, [_p, _u64, _p, _c.c_size_t]),
    ("nx_set", _c.c_int, [_p, _s, _u64, _s]),
    ("nx_save", _c.c_int, [_p, _s]),
    ("nx_debug_new", _p, [_p]),
    ("nx_debug_free", None, [_p]),
    ("nx_debug", _c.c_int, [_p, _s, _u64, _u64, _s]),
    ("nx_debug_wait", _s, [_p, _c.c_uint32]),
):
    _f = getattr(_dll, _name)
    _f.restype, _f.argtypes = _result, _args


class Error(Exception):
    pass


def _fail():
    raise Error(_dll.nx_last_error().decode("utf-8", "replace") or "failed")


class Program:
    def __init__(self, path):
        self._debuggers, self._echo = [], False
        self._h = _dll.nx_open(_os.fspath(path).encode("utf-8"))
        if not self._h:
            _fail()
        self.info = self._ask("info")

    def _ask(self, what, a=0, b=0, text=None):
        if not self._h:
            raise Error("the program was closed")
        r = _dll.nx_query(self._h, what.encode(), a, b, None if text is None else text.encode("utf-8"))
        return _fail() if r is None else _json.loads(r)

    def close(self):
        for d in self._debuggers:
            d.close()
        if self._h:
            _dll.nx_close(self._h)
            self._h = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def __del__(self):
        if getattr(self, "_h", None):
            self.close()

    # lists of dictionaries
    def functions(self): return self._ask("functions")
    def symbols(self): return self._ask("symbols")
    def imports(self): return self._ask("imports")
    def sections(self): return self._ask("sections")
    def strings(self): return self._ask("strings")
    def classes(self): return self._ask("classes")
    def log(self): return self._ask("log")

    # about one address; any address inside a function stands for the function
    def function(self, address): return self._ask("function", address)
    def instructions(self, address): return self._ask("instructions", address)
    def decompile(self, address): return self._ask("decompile", address)
    def ir(self, address): return self._ask("ir", address)
    def trace(self, address): return self._ask("trace", address)
    def callers(self, address): return self._ask("callers", address)
    def callees(self, address): return self._ask("callees", address)
    def xrefs(self, address): return self._ask("xrefs", address)
    def disassemble(self, address, count=16): return self._ask("disassemble", address, count)
    def name(self, address): return self._ask("name", address)

    def find(self, name):
        """Address of a function, symbol or your own name, or None."""
        return self._ask("find", text=name)

    def read(self, address, size):
        """Bytes of the file, fewer than asked for at the end of a section."""
        b = _c.create_string_buffer(size)
        n = _dll.nx_read(self._h, address, b, size)
        return b.raw[:n]

    def _set(self, what, address, text):
        _dll.nx_set(self._h, what.encode(), address, text.encode("utf-8")) or _fail()
        if self._echo:
            print("@%s %x %s" % (what, address, text), flush=True)

    def rename(self, address, name):
        self._set("name", address, name)

    def note(self, address, text):
        self._set("note", address, text)

    def save(self, path):
        """Writes a project file (.nxo) the workstation can open."""
        _dll.nx_save(self._h, _os.fspath(path).encode("utf-8")) or _fail()

    def debugger(self):
        d = Debugger(self)
        self._debuggers.append(d)
        return d


_REGISTERS = "rax rbx rcx rdx rsi rdi rbp rsp r8 r9 r10 r11 r12 r13 r14 r15 rip flags".split()


class Debugger:
    """Runs the real program. Breakpoint addresses are those of the file; state["slide"] leads to loaded ones."""

    def __init__(self, program):
        self._h = None
        self._h = _dll.nx_debug_new(program._h)
        if not self._h:
            _fail()
        self.state, self.log, self.timeout = {}, [], 60

    def close(self):
        """Ends a program started here; leaves one that was attached to running."""
        if self._h:
            _dll.nx_debug_free(self._h)
            self._h = None

    def _do(self, command, a=0, b=0, text=None):
        if not self._h:
            raise Error("the debugger was closed")
        _dll.nx_debug(self._h, command.encode(), a, b, None if text is None else text.encode("utf-8")) or _fail()

    def wait(self, seconds=None):
        r = _dll.nx_debug_wait(self._h, int((self.timeout if seconds is None else seconds) * 1000))
        if r is None:
            _fail()
        self.state = _json.loads(r)
        self.log += self.state.pop("log")
        return self.state

    def _move(self, *a):
        self._do(*a)
        return self.wait()

    # each returns the state at the next stop or at the end; state["state"] is "running" after the timeout
    def start(self, arguments=""): return self._move("start", 0, 0, arguments)
    def start_dll(self, host, arguments=""): return self._move("start_dll", 0, 0, host + "\n" + arguments)
    def attach(self, pid): return self._move("attach", pid)
    def resume(self): return self._move("continue")
    def into(self): return self._move("into")
    def over(self): return self._move("over")
    def out(self): return self._move("out")
    def pause(self): return self._move("pause")

    def run(self):
        """Continues without waiting, for example to call pause() later."""
        self._do("continue")

    def stop(self):
        self._do("stop")
        return self.wait(0)

    def detach(self):
        self._do("detach")
        return self.wait(0)

    def breakpoint(self, address, condition=None):
        """Sets or removes a breakpoint. The condition is an expression such as 'ecx == 5 && [rsp+8] > 2'."""
        self._do("breakpoint", address)
        if condition:
            self._do("condition", address, 0, condition)

    def watch(self, slot, address, size=4, kind="write", loaded=False, condition=""):
        """Hardware breakpoint 0..3. kind: none, execute, write or access."""
        k = {"none": 0, "execute": 1, "write": 2, "access": 3}[kind]
        self._do("watch", address, slot | k << 8 | size << 16 | int(loaded) << 24, condition)

    def set_register(self, name, value): self._do("register", _REGISTERS.index(name), value & (1 << 64) - 1)
    def select_thread(self, tid): self._do("thread", tid)
    def write(self, address, data): self._do("write", address, 0, data.hex())

    def read(self, address, size):
        """Memory of the paused program, by loaded address. Stops at the first unreadable byte."""
        out = bytearray()
        while len(out) < size:
            at = address + len(out)
            self._do("memory", at)
            for _ in range(500):
                s = self.wait(0.01)
                if s["memory_address"] == at:
                    break
            else:
                raise Error("the program did not answer")
            for b in s["memory"]:
                if b is None or len(out) == size:
                    return bytes(out)
                out.append(b)
        return bytes(out)


def open(path):
    return Program(path)


# --- scripts started from the workstation ---
def current():
    """The program open in the workstation, with its names and notes as they are now.
    rename() and note() also change it there."""
    path = _os.environ.get("NEXUS_FILE")
    if not path:
        raise Error("this script was not started from the workstation")
    p = Program(path)
    p._echo = True
    return p


def cursor():
    """The selected address."""
    return int(_os.environ.get("NEXUS_CURSOR", "0"))


def show(address):
    """Shows this address in the workstation."""
    print("@go %x" % address, flush=True)
