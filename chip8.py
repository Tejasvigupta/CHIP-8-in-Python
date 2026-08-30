import logging
import random
from collections import deque
from typing import Optional

from font_data import FONT_DATA

logger = logging.getLogger(__name__)

MEMORY_SIZE = 4096
ROM_START = 0x200
FONT_START = 0x50
DISPLAY_WIDTH = 64
DISPLAY_HEIGHT = 32
MAX_ROM_SIZE = MEMORY_SIZE - ROM_START 

class Chip8:
    def __init__(self,mode: Optional[str] = "original"):
        self.memory = bytearray(MEMORY_SIZE)
        self.V = [0]*16
        self.I = 0
        self.pc = ROM_START
        self.stack = deque()
        self.display = [[0]* DISPLAY_WIDTH for _ in range(DISPLAY_HEIGHT)]
        self.keys = [0] * 16
        self.delay_timer = 0
        self.sound_timer = 0
        self.rom_len = 0
        self.load_font()
        self.mode = mode
        

    def load_font(self):
        address = FONT_START
        for font in FONT_DATA:
            self.memory[address] = font
            address+=1

    def load_rom_file(self,file_name):
        with open(file_name,"rb") as file:
            binary_data = file.read()

        idx = ROM_START
        self.rom_len = len(binary_data)
        if self.rom_len>MAX_ROM_SIZE:
            raise ValueError(
            f"ROM is too large: {len(binary_data)} bytes; "
            f"maximum is {MAX_ROM_SIZE} bytes"
        )
        for data in binary_data:
            self.memory[idx] = data
            idx+=1

    def fetch(self):
        opcode = (self.memory[self.pc]<<8) | self.memory[self.pc+1]
        logger.debug("PC=%04X OPCODE=%04X", self.pc, opcode)
        self.pc+=2
        return opcode

    def decode(self,data):
        instruction = (data>>12)&0xF
        X = (data>>8)&0xF
        Y = (data>>4)&0xF
        N = (data)&0xF
        NN = (data)&0xFF
        NNN = (data)&0xFFF
 
        return instruction, X, NN, NNN, Y, N

    def update_timer(self):
        if self.sound_timer>0:
            self.sound_timer-=1

        if self.delay_timer>0:
            self.delay_timer-=1

    def cycle(self):
        opcode = self.fetch()
        decoded_values = self.decode(opcode)
        self.execute(opcode,decoded_values)

    def execute(self, opcode, decoded_values):
        instruction, X, NN, NNN, Y, N = decoded_values

        if instruction == 0x6:
            self.V[X] = NN

        elif instruction == 0x7:
            self.V[X] = (self.V[X] + NN) & 0xFF

        elif instruction == 0x1:
            self.pc = NNN

        elif instruction == 0x3:
            if self.V[X] == NN:
                self.pc+=2

        elif instruction == 0x4:
            if self.V[X] != NN:
                self.pc+=2

        elif instruction == 0x5 and N == 0 :
            if self.V[X] == self.V[Y]:
                self.pc+=2

        elif instruction == 0x9 and N == 0 :
            if self.V[X] != self.V[Y]:
                self.pc+=2

        elif instruction == 0xA:
            self.I = NNN

        elif instruction == 0x2:
            self.stack.append(self.pc)
            self.pc = NNN

        elif instruction == 0x0 and X == 0x0 and NN == 0xEE:
            self.pc = self.stack.pop()

        elif instruction == 0x0 and X == 0x0 and NN == 0xE0:
            self.display = [[0] * 64 for _ in range(32)]

        elif instruction == 0x8:
            self.handle_8xy(N,X,Y)

        elif instruction == 0xB:
            self.pc = NNN + self.V[0]

        elif instruction == 0xC:
            self.V[X] = random.randint(0,255) & NN

        elif instruction == 0xD:
            self.handle_draw(N,X,Y)

        elif instruction == 0xE:
            if NN == 0x9E:
                if self.keys[self.V[X]]:
                    self.pc+=2

            elif NN == 0xA1 and not self.keys[self.V[X]]:
                    self.pc+=2

        elif instruction == 0xF:
            self.handle_fx(NN,X)

    def handle_8xy(self,N,X,Y):
        if N == 0x0:
            self.V[X] = self.V[Y]

        elif N == 0x1:
            self.V[X] = self.V[X] | self.V[Y]

        elif N == 0x2:
            self.V[X] = self.V[X] & self.V[Y]

        elif N == 0x3:
            self.V[X] = self.V[X] ^ self.V[Y]

        elif N == 0x4:
            total = self.V[X] + self.V[Y]
            if total > 0xFF:
                self.V[0xF] = 1
            else:
                self.V[0XF] = 0

            self.V[X] = total & 0xFF

        elif N == 0x5:
            total = self.V[X] - self.V[Y]
            if total< 0x0:
                self.V[0xF] = 0
            else:
                self.V[0xF] = 1

            self.V[X] = total & 0xFF

        elif N == 0x6:
            if self.mode == "original":
                self.V[X] = self.V[Y]
            self.V[0xF] = self.V[X] & 0x1
            self.V[X] = self.V[X] >> 1

        elif N == 0x7:
            total = self.V[Y] - self.V[X]
            if total< 0x0:
                self.V[0xF] = 0
            else:
                self.V[0xF] = 1

            self.V[X] = total & 0xFF

        elif N == 0xE:
            if self.mode == "original":
                self.V[X] = self.V[Y]
            self.V[0xF] = self.V[X]>>7
            self.V[X] = (self.V[X] << 1) & 0xFF

        else:
            raise ValueError(f"Unknown 8XY opcode ending: {N:X}")


    def handle_fx(self,NN,X):
        if NN == 0x07:
            self.V[X] = self.delay_timer

        elif NN == 0x15:
            self.delay_timer = self.V[X]

        elif NN == 0x18:
            self.sound_timer = self.V[X]

        elif NN == 0x1E:
            self.I += self.V[X]

        elif NN == 0x29:
            self.I = 0x50 + self.V[X]*5

        elif NN == 0x33:
            number = self.V[X]
            self.memory[self.I] = number//100
            self.memory[self.I + 1] = (number%100)//10
            self.memory[self.I + 2] = number%10

        elif NN == 0x55:
            for i in range(X+1):
                self.memory[self.I+i] = self.V[i]

            if self.mode == "original":
                self.I += ( X + 1)

        elif NN == 0x65:
            for i in range(X+1):
                self.V[i] = self.memory[self.I+i]

            if self.mode == "original":
                self.I += ( X + 1)

        elif NN == 0x0A:
            key_pressed = False
            for idx,key in enumerate(self.keys):
                if key:
                    key_pressed = True
                    self.V[X] = idx
                    break
            if not key_pressed:
                self.pc-=2

        else:
            raise ValueError(f"Unknown 8XY opcode ending: {NN:X}")

    def handle_draw(self,N,X,Y):
        original_x = self.V[X]
        original_y = self.V[Y]
        self.V[0xF] = 0
        for i in range(N):
            start_x = original_x
            start_y = original_y + i
            current = self.memory[self.I + i]
            for j in range(7,-1,-1):
                offset = 7 - j
                current_bit = (current>>j) & 0x1
                start_y_mod = start_y%32
                start_x_mod = (start_x + offset)%64
                if current_bit == 1 and self.display[start_y_mod][start_x_mod] == 1:
                    self.V[0xF] = 1

                self.display[start_y_mod][start_x_mod] ^= current_bit


