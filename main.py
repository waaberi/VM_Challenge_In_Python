import typing
import array
import sys

class VM:
    def __init__(self, register_amount: int = 8, address_space: int = 2**15):
        self.registers = [0] * register_amount
        self.stack: list[int] = []
        self.memory = [0] * address_space

        self.functions: list[typing.Optional[typing.Callable[..., None]]] = [
            self.halt,  # 0
            self.set,   # 1
            self.push,  # 2
            self.pop,   # 3
            self.eq,    # 4
            self.gt,    # 5
            self.jmp,   # 6
            self.jt,    # 7
            self.jf,    # 8
            self.add,   # 9
            self.mult,  # 10
            self.mod,   # 11
            self.myand, # 12
            self.myor,  # 13
            self.mynot, # 14
            self.rmem,  # 15
            self.wmem,  # 16
            self.call,  # 17
            self.ret,   # 18
            self.out,   # 19
            self.myin,  # 20
            self.noop   # 21
        ]

        self.instruction: int = 0
        self.code_length: int = 0
        self.debug: bool = False
        self.input_buffer: str | None = None

    def _format(self, *args: int) -> tuple[int, ...]:
        return tuple(arg & 0xFFFF for arg in args)

    def _val_or_reg_deref(self, a: int) -> int:
        if a < 2**15:
            return a
        elif (reg_idx := a - 2**15) >= len(self.registers):
            self.halt()
            raise ValueError(f"Error at {self.instruction}. Invalid register address: {reg_idx}. Register indexes go from 0 to {len(self.registers) - 1}. Preemptively halted.")
        else:
            return self.registers[reg_idx]
        
    def _val_or_reg_deref_many(self, *args: int) -> tuple[int, ...]:
        return tuple(self._val_or_reg_deref(arg) for arg in args)
    
    def _store_reg(self, address: int, value: int):
        address -= 2**15
        if not 0 <= address < len(self.registers):
            self.halt()
            raise ValueError(f"Error at {self.instruction}. Invalid register address: {address}. Register indexes go from 0 to {len(self.registers) - 1}. Preemptively halted.")
        else:
            self.registers[address] = value

    def _store_mem(self, address: int, value: int):
        if not 0 <= address < 2**15:
            self.halt()
            raise ValueError(f"Error at {self.instruction}. Invalid memory address: {address}. The address space is {2**15} Halting pre-emptively.")
        else:
            self.memory[address] = value

    def load_file(self, filename: str):
        with open(filename, 'rb') as f:
            code = array.array('H', f.read())
        
        if sys.byteorder == 'big':
            code.byteswap()
        
        self.load_code(list(code))
    
    def load_code(self, code: list[int]):
        if len(code) > len(self.memory):
            raise ValueError(f"Not enough memory space for the code.")
        for i, bin in enumerate(code):
            self.memory[i] = bin
        self.code_length = len(code)

    def halt(self): # 0
        self.instruction = self.code_length

    def set(self, a: int, b: int): # 1
        b = self._val_or_reg_deref(b)
        self._store_reg(a, b)

    def push(self, a: int): # 2
        self.stack.append(self._val_or_reg_deref(a))

    def pop(self, a: int): # 3
        if len(self.stack) == 0:
            self.halt()
            raise ValueError(f"Error at {self.instruction}. Stack Underflow. Halted pre-emptively.")
        else:
            self._store_reg(a, self.stack.pop())

    def eq(self, a: int, b: int, c: int): # 4
        b, c = self._val_or_reg_deref_many(b, c)
        self._store_reg(a, b == c)

    def gt(self, a: int, b: int, c: int): # 5
        b, c = self._val_or_reg_deref_many(b, c)
        self._store_reg(a, b > c)

    def jmp(self, a: int): # 6
        self.instruction = self._val_or_reg_deref(a)

    def jt(self, a: int, b: int): # 7
        a = self._val_or_reg_deref(a)
        if a: self.jmp(b)

    def jf(self, a: int, b: int): # 8
        a = self._val_or_reg_deref(a)
        if not a: self.jmp(b)

    def add(self, a: int, b: int, c: int): # 9
        b, c = self._val_or_reg_deref_many(b, c)
        self._store_reg(a, (b + c) % 2 ** 15)

    def mult(self, a: int, b: int, c: int): # 10
        b, c = self._val_or_reg_deref_many(b, c)
        self._store_reg(a, (b * c) % 2 ** 15)

    def mod(self, a: int, b: int, c: int): # 11
        b, c = self._val_or_reg_deref_many(b, c)
        self._store_reg(a, b % c)

    def myand(self, a: int, b: int, c: int): # 12
        b, c = self._val_or_reg_deref_many(b, c)
        self._store_reg(a, b & c)

    def myor(self, a: int, b: int, c: int): # 13
        b, c = self._val_or_reg_deref_many(b, c)
        self._store_reg(a, b | c)

    def mynot(self, a: int, b: int): # 14
        b = self._val_or_reg_deref(b)
        self._store_reg(a, ~b & 0x7FFF)

    def rmem(self, a: int, b: int): # 15
        b_addr = self._val_or_reg_deref(b)
        if not 0 <= b_addr < 2**15:
            self.halt()
            raise ValueError(f"Error at {self.instruction}. Invalid memory address: {b_addr}. The address space is {2**15} Halting pre-emptively.")
        self._store_reg(a, self.memory[self._val_or_reg_deref(b)])

    def wmem(self, a: int, b: int): # 16
        a, b = self._val_or_reg_deref_many(a, b)
        self._store_mem(a, b)

    def call(self, a: int): # 17
        self.push(self.instruction)
        self.jmp(a)

    def ret(self): # 18
        if len(self.stack) == 0:
            self.halt()
        else:
            self.jmp(self.stack.pop())

    def out(self, a: int): # 19
        a = self._val_or_reg_deref(a)
        print(chr(a), end="")

    def myin(self, a: int): # 20
        if not self.input_buffer:
            self.input_buffer = input() + "\n"
        char = self.input_buffer[0]
        self.input_buffer = self.input_buffer[1:]
        self._store_reg(a, ord(char))

    def noop(self): # 21
        pass

    def run(self):
        if self.code_length == 0:
            raise ValueError("No code loaded into memory.")
        while self.instruction < self.code_length:
            opcode = self.memory[self.instruction]
            if not 0 <= opcode < len(self.functions) or not (func := self.functions[opcode]):
                self.halt()
                raise ValueError(f"Invalid instruction at {self.instruction}. Halting preemptively.")
            argcount = func.__code__.co_argcount
            actual_args = self._format(*self.memory[self.instruction+1:self.instruction+argcount]) # this is a little silly but whatever. it works.
            self.instruction += argcount
            if self.debug:
                print(f"{func.__name__}, {actual_args=}, {self.stack=}, {self.instruction=}")
            func(*actual_args)

pc = VM()
#pc.debug = True
pc.load_file("challenge.bin")
pc.run()