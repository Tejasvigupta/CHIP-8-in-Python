import pygame
from chip8 import Chip8
import time
from keymap import KEYMAP
import logging
import argparse

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)


parser = argparse.ArgumentParser(description="CHIP-8 Emulator")
parser.add_argument("rom", help="Path to the CHIP-8 ROM file")
parser.add_argument(
    "--primary", 
    type=int, 
    nargs=3, 
    default=[100, 175, 128],  # Default to Green
    help="Primary color as 3 space-separated RGB values (default: 0 255 0)"
)
parser.add_argument(
    "--secondary", 
    type=int, 
    nargs=3, 
    default=[0, 0, 0],   # Default
)

args = parser.parse_args()

chip8 = Chip8(mode="original")
chip8.load_rom_file(args.rom)

pygame.init()

SCALE = 20
TIMER_RATE = 1.0 / 60.0
CPU_RATE = 1.0 / 420.0
SOUND_PLAYING = False

beep_sound = pygame.mixer.Sound("beep.wav")
screen = pygame.display.set_mode((64*SCALE, 32*SCALE))

running = True
start_time_timer = time.perf_counter()
start_time_cpu = time.perf_counter()
clock = pygame.time.Clock()

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        elif event.type == pygame.KEYDOWN:
            if event.key in KEYMAP:
                chip8.keys[KEYMAP[event.key]] = True

        elif event.type == pygame.KEYUP:
            if event.key in KEYMAP:
                chip8.keys[KEYMAP[event.key]] = False

    if SOUND_PLAYING:
        if chip8.sound_timer == 0:
            SOUND_PLAYING = False
            beep_sound.stop()

    else:
        if chip8.sound_timer>0:
            SOUND_PLAYING = True
            beep_sound.play(-1) 

    screen.fill(args.primary)
    now = time.perf_counter()
    
    while now - start_time_cpu >= CPU_RATE:
        chip8.cycle()
        start_time_cpu += CPU_RATE
        
    while now - start_time_timer >= TIMER_RATE:
        chip8.update_timer()
        start_time_timer += TIMER_RATE

    for row in range(len(chip8.display)):
        for col in range(len(chip8.display[row])):
            if chip8.display[row][col] == 1:
                pygame.draw.rect(screen,pygame.Color(args.secondary),(col*SCALE,row*SCALE,SCALE,SCALE))


    pygame.display.flip()
    clock.tick(60)

pygame.quit()