# CHIP-8 Emulator in Python

A lightweight CHIP-8 emulator written in Python using Pygame. It implements the CHIP-8 CPU, memory, timers, keypad input, sound, and 64×32 monochrome display, with support for original CHIP-8 instruction quirks.

![CHIP-8 emulator running Octojam](assets/chip8-emulator.png)

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

Provide your own CHIP-8 ROM:

```bash
python main.py path/to/rom.ch8
```

Display colors can be customized with RGB values:

```bash
python main.py path/to/rom.ch8 --primary 100 175 128 --secondary 0 0 0
```

## Controls

The CHIP-8 keypad is mapped to the keyboard as follows:

```text
CHIP-8       Keyboard
1 2 3 C      1 2 3 4
4 5 6 D      Q W E R
7 8 9 E      A S D F
A 0 B F      Z X C V
```

## Tests

```bash
pytest
```

ROM files are not included. Only use ROMs that you are legally permitted to run.
