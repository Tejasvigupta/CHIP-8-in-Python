import pytest

from chip8 import Chip8


@pytest.fixture
def chip8():
    emulator = Chip8()

    # Keeps tests independent of however you eventually expose
    # mode selection through __init__.
    emulator.mode = "modern"

    return emulator


def run_opcode(chip8, opcode):
    """
    Put one opcode at the current PC and execute exactly one CPU cycle.
    """
    pc = chip8.pc

    chip8.memory[pc] = (opcode >> 8) & 0xFF
    chip8.memory[pc + 1] = opcode & 0xFF

    chip8.cycle()


# ---------------------------------------------------------------------------
# Fetch / Decode
# ---------------------------------------------------------------------------


def test_fetch_combines_two_bytes(chip8):
    chip8.memory[chip8.pc] = 0x63
    chip8.memory[chip8.pc + 1] = 0x05

    opcode = chip8.fetch()

    assert opcode == 0x6305


def test_fetch_advances_pc_by_two(chip8):
    original_pc = chip8.pc

    chip8.memory[original_pc] = 0x63
    chip8.memory[original_pc + 1] = 0x05

    chip8.fetch()

    assert chip8.pc == original_pc + 2


def test_decode_extracts_opcode_fields(chip8):
    decoded = chip8.decode(0xABCD)

    instruction, X, NN, NNN, Y, N = decoded

    assert instruction == 0xA
    assert X == 0xB
    assert NN == 0xCD
    assert NNN == 0xBCD
    assert Y == 0xC
    assert N == 0xD


# ---------------------------------------------------------------------------
# 00E0 / 00EE
# ---------------------------------------------------------------------------


def test_00e0_clears_display(chip8):
    chip8.display[5][10] = 1
    chip8.display[20][30] = 1

    run_opcode(chip8, 0x00E0)

    assert all(
        pixel == 0
        for row in chip8.display
        for pixel in row
    )


def test_00ee_returns_from_subroutine(chip8):
    chip8.stack.append(0x345)

    run_opcode(chip8, 0x00EE)

    assert chip8.pc == 0x345


# ---------------------------------------------------------------------------
# 1NNN / 2NNN
# ---------------------------------------------------------------------------


def test_1nnn_jumps_to_address(chip8):
    run_opcode(chip8, 0x1456)

    assert chip8.pc == 0x456


def test_2nnn_calls_subroutine(chip8):
    original_pc = chip8.pc

    run_opcode(chip8, 0x2456)

    assert chip8.pc == 0x456
    assert chip8.stack.pop() == original_pc + 2


# ---------------------------------------------------------------------------
# 3XNN / 4XNN
# ---------------------------------------------------------------------------


def test_3xnn_skips_when_equal(chip8):
    chip8.V[3] = 5
    original_pc = chip8.pc

    run_opcode(chip8, 0x3305)

    assert chip8.pc == original_pc + 4


def test_3xnn_does_not_skip_when_not_equal(chip8):
    chip8.V[3] = 4
    original_pc = chip8.pc

    run_opcode(chip8, 0x3305)

    assert chip8.pc == original_pc + 2


def test_4xnn_skips_when_not_equal(chip8):
    chip8.V[3] = 4
    original_pc = chip8.pc

    run_opcode(chip8, 0x4305)

    assert chip8.pc == original_pc + 4


def test_4xnn_does_not_skip_when_equal(chip8):
    chip8.V[3] = 5
    original_pc = chip8.pc

    run_opcode(chip8, 0x4305)

    assert chip8.pc == original_pc + 2


# ---------------------------------------------------------------------------
# 5XY0 / 9XY0
# ---------------------------------------------------------------------------


def test_5xy0_skips_when_registers_equal(chip8):
    chip8.V[1] = 10
    chip8.V[2] = 10
    original_pc = chip8.pc

    run_opcode(chip8, 0x5120)

    assert chip8.pc == original_pc + 4


def test_9xy0_skips_when_registers_not_equal(chip8):
    chip8.V[1] = 10
    chip8.V[2] = 20
    original_pc = chip8.pc

    run_opcode(chip8, 0x9120)

    assert chip8.pc == original_pc + 4


# ---------------------------------------------------------------------------
# 6XNN / 7XNN
# ---------------------------------------------------------------------------


def test_6xnn_sets_register(chip8):
    run_opcode(chip8, 0x6305)

    assert chip8.V[3] == 5


def test_7xnn_adds_value_to_register(chip8):
    chip8.V[3] = 10

    run_opcode(chip8, 0x7305)

    assert chip8.V[3] == 15


def test_7xnn_wraps_on_overflow(chip8):
    chip8.V[3] = 250

    run_opcode(chip8, 0x730A)

    assert chip8.V[3] == 4


# ---------------------------------------------------------------------------
# 8XY0 / 8XY1 / 8XY2 / 8XY3
# ---------------------------------------------------------------------------


def test_8xy0_copies_vy_into_vx(chip8):
    chip8.V[2] = 42

    run_opcode(chip8, 0x8120)

    assert chip8.V[1] == 42


def test_8xy1_or(chip8):
    chip8.V[1] = 0b1010
    chip8.V[2] = 0b1100

    run_opcode(chip8, 0x8121)

    assert chip8.V[1] == 0b1110


def test_8xy2_and(chip8):
    chip8.V[1] = 0b1010
    chip8.V[2] = 0b1100

    run_opcode(chip8, 0x8122)

    assert chip8.V[1] == 0b1000


def test_8xy3_xor(chip8):
    chip8.V[1] = 0b1010
    chip8.V[2] = 0b1100

    run_opcode(chip8, 0x8123)

    assert chip8.V[1] == 0b0110


# ---------------------------------------------------------------------------
# 8XY4 - ADD with carry
# ---------------------------------------------------------------------------


def test_8xy4_adds_registers_without_carry(chip8):
    chip8.V[1] = 10
    chip8.V[2] = 20

    run_opcode(chip8, 0x8124)

    assert chip8.V[1] == 30
    assert chip8.V[0xF] == 0


def test_8xy4_sets_carry_on_overflow(chip8):
    chip8.V[1] = 250
    chip8.V[2] = 10

    run_opcode(chip8, 0x8124)

    assert chip8.V[1] == 4
    assert chip8.V[0xF] == 1


# ---------------------------------------------------------------------------
# 8XY5 - SUB
# ---------------------------------------------------------------------------


def test_8xy5_subtracts_without_borrow(chip8):
    chip8.V[1] = 20
    chip8.V[2] = 10

    run_opcode(chip8, 0x8125)

    assert chip8.V[1] == 10
    assert chip8.V[0xF] == 1


def test_8xy5_sets_borrow_flag(chip8):
    chip8.V[1] = 5
    chip8.V[2] = 10

    run_opcode(chip8, 0x8125)

    assert chip8.V[1] == 251
    assert chip8.V[0xF] == 0


# ---------------------------------------------------------------------------
# 8XY6 - SHR
# ---------------------------------------------------------------------------


def test_8xy6_shifts_vx_in_modern_mode(chip8):
    chip8.mode = "modern"

    chip8.V[1] = 11
    chip8.V[2] = 100

    run_opcode(chip8, 0x8126)

    assert chip8.V[1] == 5
    assert chip8.V[0xF] == 1


def test_8xy6_uses_vy_in_original_mode(chip8):
    chip8.mode = "original"

    chip8.V[1] = 100
    chip8.V[2] = 11

    run_opcode(chip8, 0x8126)

    assert chip8.V[1] == 5
    assert chip8.V[0xF] == 1


# ---------------------------------------------------------------------------
# 8XY7 - SUBN
# ---------------------------------------------------------------------------


def test_8xy7_sets_vx_to_vy_minus_vx(chip8):
    chip8.V[1] = 5
    chip8.V[2] = 20

    run_opcode(chip8, 0x8127)

    assert chip8.V[1] == 15
    assert chip8.V[0xF] == 1


def test_8xy7_handles_borrow(chip8):
    chip8.V[1] = 20
    chip8.V[2] = 5

    run_opcode(chip8, 0x8127)

    assert chip8.V[1] == 241
    assert chip8.V[0xF] == 0


# ---------------------------------------------------------------------------
# 8XYE - SHL
# ---------------------------------------------------------------------------


def test_8xye_shifts_vx_in_modern_mode(chip8):
    chip8.mode = "modern"

    chip8.V[1] = 0b10000001

    run_opcode(chip8, 0x812E)

    assert chip8.V[1] == 0b00000010
    assert chip8.V[0xF] == 1


def test_8xye_uses_vy_in_original_mode(chip8):
    chip8.mode = "original"

    chip8.V[1] = 1
    chip8.V[2] = 0b10000001

    run_opcode(chip8, 0x812E)

    assert chip8.V[1] == 0b00000010
    assert chip8.V[0xF] == 1


# ---------------------------------------------------------------------------
# ANNN / BNNN
# ---------------------------------------------------------------------------


def test_annn_sets_index_register(chip8):
    run_opcode(chip8, 0xAABC)

    assert chip8.I == 0xABC


def test_bnnn_jumps_to_nnn_plus_v0(chip8):
    chip8.V[0] = 5

    run_opcode(chip8, 0xB300)

    assert chip8.pc == 0x305


# ---------------------------------------------------------------------------
# CXNN
# ---------------------------------------------------------------------------


def test_cxnn_masks_random_number(chip8, monkeypatch):
    monkeypatch.setattr(
        "chip8.random.randint",
        lambda _start, _end: 0b10101100,
    )

    run_opcode(chip8, 0xC0F0)

    assert chip8.V[0] == 0b10100000


# ---------------------------------------------------------------------------
# DXYN
# ---------------------------------------------------------------------------


def test_dxyn_draws_sprite(chip8):
    chip8.I = 0x300
    chip8.memory[0x300] = 0b10000000

    chip8.V[0] = 0
    chip8.V[1] = 0

    run_opcode(chip8, 0xD011)

    assert chip8.display[0][0] == 1
    assert chip8.V[0xF] == 0


def test_dxyn_sets_collision_flag(chip8):
    chip8.I = 0x300
    chip8.memory[0x300] = 0b10000000

    chip8.V[0] = 0
    chip8.V[1] = 0

    run_opcode(chip8, 0xD011)
    run_opcode(chip8, 0xD011)

    assert chip8.display[0][0] == 0
    assert chip8.V[0xF] == 1


# ---------------------------------------------------------------------------
# EX9E / EXA1
# ---------------------------------------------------------------------------


def test_ex9e_skips_when_key_is_pressed(chip8):
    chip8.V[1] = 5
    chip8.keys[5] = True

    original_pc = chip8.pc

    run_opcode(chip8, 0xE19E)

    assert chip8.pc == original_pc + 4


def test_ex9e_does_not_skip_when_key_not_pressed(chip8):
    chip8.V[1] = 5
    chip8.keys[5] = False

    original_pc = chip8.pc

    run_opcode(chip8, 0xE19E)

    assert chip8.pc == original_pc + 2


def test_exa1_skips_when_key_not_pressed(chip8):
    chip8.V[1] = 5
    chip8.keys[5] = False

    original_pc = chip8.pc

    run_opcode(chip8, 0xE1A1)

    assert chip8.pc == original_pc + 4


# ---------------------------------------------------------------------------
# FX07 / FX15 / FX18
# ---------------------------------------------------------------------------


def test_fx07_reads_delay_timer(chip8):
    chip8.delay_timer = 20

    run_opcode(chip8, 0xF107)

    assert chip8.V[1] == 20


def test_fx15_sets_delay_timer(chip8):
    chip8.V[1] = 30

    run_opcode(chip8, 0xF115)

    assert chip8.delay_timer == 30


def test_fx18_sets_sound_timer(chip8):
    chip8.V[1] = 15

    run_opcode(chip8, 0xF118)

    assert chip8.sound_timer == 15


# ---------------------------------------------------------------------------
# FX1E
# ---------------------------------------------------------------------------


def test_fx1e_adds_vx_to_i(chip8):
    chip8.I = 0x300
    chip8.V[1] = 10

    run_opcode(chip8, 0xF11E)

    assert chip8.I == 0x30A


# ---------------------------------------------------------------------------
# FX29
# ---------------------------------------------------------------------------


def test_fx29_points_i_to_font_character(chip8):
    chip8.V[1] = 0xA

    run_opcode(chip8, 0xF129)

    assert chip8.I == 0x50 + (0xA * 5)


# ---------------------------------------------------------------------------
# FX33
# ---------------------------------------------------------------------------


def test_fx33_stores_bcd(chip8):
    chip8.I = 0x300
    chip8.V[1] = 231

    run_opcode(chip8, 0xF133)

    assert chip8.memory[0x300] == 2
    assert chip8.memory[0x301] == 3
    assert chip8.memory[0x302] == 1


# ---------------------------------------------------------------------------
# FX55
# ---------------------------------------------------------------------------


def test_fx55_stores_registers_in_memory(chip8):
    chip8.mode = "modern"
    chip8.I = 0x300

    chip8.V[0] = 10
    chip8.V[1] = 20
    chip8.V[2] = 30

    run_opcode(chip8, 0xF255)

    assert chip8.memory[0x300:0x303] == bytes([10, 20, 30])


def test_fx55_leaves_i_unchanged_in_modern_mode(chip8):
    chip8.mode = "modern"
    chip8.I = 0x300

    run_opcode(chip8, 0xF255)

    assert chip8.I == 0x300


def test_fx55_increments_i_in_original_mode(chip8):
    chip8.mode = "original"
    chip8.I = 0x300

    run_opcode(chip8, 0xF255)

    assert chip8.I == 0x303


# ---------------------------------------------------------------------------
# FX65
# ---------------------------------------------------------------------------


def test_fx65_loads_registers_from_memory(chip8):
    chip8.mode = "modern"
    chip8.I = 0x300

    chip8.memory[0x300:0x303] = bytes([10, 20, 30])

    run_opcode(chip8, 0xF265)

    assert chip8.V[0] == 10
    assert chip8.V[1] == 20
    assert chip8.V[2] == 30


def test_fx65_leaves_i_unchanged_in_modern_mode(chip8):
    chip8.mode = "modern"
    chip8.I = 0x300

    run_opcode(chip8, 0xF265)

    assert chip8.I == 0x300


def test_fx65_increments_i_in_original_mode(chip8):
    chip8.mode = "original"
    chip8.I = 0x300

    run_opcode(chip8, 0xF265)

    assert chip8.I == 0x303


# ---------------------------------------------------------------------------
# FX0A
# ---------------------------------------------------------------------------


def test_fx0a_stores_pressed_key(chip8):
    chip8.keys[7] = True

    run_opcode(chip8, 0xF10A)

    assert chip8.V[1] == 7


def test_fx0a_repeats_instruction_when_no_key_pressed(chip8):
    original_pc = chip8.pc

    run_opcode(chip8, 0xF10A)

    assert chip8.pc == original_pc


# ---------------------------------------------------------------------------
# Timers
# ---------------------------------------------------------------------------


def test_update_timer_decrements_delay_timer(chip8):
    chip8.delay_timer = 2

    chip8.update_timer()

    assert chip8.delay_timer == 1


def test_update_timer_decrements_sound_timer(chip8):
    chip8.sound_timer = 2

    chip8.update_timer()

    assert chip8.sound_timer == 1


def test_update_timer_does_not_go_below_zero(chip8):
    chip8.delay_timer = 0
    chip8.sound_timer = 0

    chip8.update_timer()

    assert chip8.delay_timer == 0
    assert chip8.sound_timer == 0


# ---------------------------------------------------------------------------
# ROM loading
# ---------------------------------------------------------------------------


def test_load_rom_places_bytes_at_rom_start(chip8, tmp_path):
    rom = tmp_path / "test.ch8"
    rom.write_bytes(bytes([0x63, 0x05, 0x12, 0x00]))

    start = chip8.pc

    chip8.load_rom_file(rom)

    assert chip8.memory[start:start + 4] == bytes(
        [0x63, 0x05, 0x12, 0x00]
    )


# ---------------------------------------------------------------------------
# Error handling
# ---------------------------------------------------------------------------


def test_unknown_8xy_opcode_raises_error(chip8):
    with pytest.raises(ValueError):
        chip8.handle_8xy(0x9, 1, 2)


def test_unknown_fx_opcode_raises_error(chip8):
    with pytest.raises(ValueError):
        chip8.handle_fx(0xFF, 1)