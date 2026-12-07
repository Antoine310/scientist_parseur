#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

enum { BOOT = 0x100, RAM_BYTES = 4096, MAX_IMAGE_WORDS = 128 };
static uint32_t reported_trap;
static unsigned reports;

static uint32_t memory_read(const uint8_t *image, uint32_t address, unsigned width) {
    uint32_t value = 0;
    if (address > RAM_BYTES - width) {
        fputs("reference memory read out of range\n", stderr);
        exit(3);
    }
    for (unsigned lane = 0; lane < width; ++lane)
        value |= (uint32_t)image[address + lane] << (8 * lane);
    return value;
}

static uint32_t bus_load(const uint8_t *image, uint32_t address, unsigned width) {
    const uint32_t value = memory_read(image, address, width);
    if (address < BOOT)
        printf("REF_LOAD %08" PRIx32 " %u %08" PRIx32 "\n", address, width, value);
    return value;
}

static void bus_store(uint8_t *image, uint32_t address, unsigned width, uint32_t value, int observe) {
    if (address > RAM_BYTES - width || (observe && address >= BOOT)) {
        fputs("reference memory write out of range\n", stderr);
        exit(3);
    }
    for (unsigned lane = 0; lane < width; ++lane)
        image[address + lane] = (uint8_t)(value >> (8 * lane));
    if (observe)
        printf("REF_STORE %08" PRIx32 " %u %08" PRIx32 "\n",
               address, width, memory_read(image, address, width));
}

#define MINIRV32_RAM_IMAGE_OFFSET 0u
#define MINI_RV32_RAM_SIZE RAM_BYTES
#define MINIRV32_IMPLEMENTATION
#define MINIRV32_CUSTOM_MEMORY_BUS
#define MINIRV32_LOAD1(address) bus_load(image, address, 1)
#define MINIRV32_LOAD2(address) bus_load(image, address, 2)
#define MINIRV32_LOAD4(address) bus_load(image, address, 4)
#define MINIRV32_LOAD1_SIGNED(address) ((int8_t)MINIRV32_LOAD1(address))
#define MINIRV32_LOAD2_SIGNED(address) ((int16_t)MINIRV32_LOAD2(address))
#define MINIRV32_STORE1(address, value) bus_store(image, address, 1, value, 1)
#define MINIRV32_STORE2(address, value) bus_store(image, address, 2, value, 1)
#define MINIRV32_STORE4(address, value) bus_store(image, address, 4, value, 1)
#define MINIRV32_POSTEXEC(pc, instruction, trap) do { reported_trap = trap; ++reports; } while (0)
#include "mini-rv32ima.h"

int main(int argc, char **argv) {
    if (argc != 2)
        return 2;
    FILE *source = fopen(argv[1], "r");
    if (!source)
        return 2;
    uint8_t image[RAM_BYTES] = {0};
    uint32_t word;
    unsigned count = 0;
    while (fscanf(source, "%" SCNx32, &word) == 1) {
        if (count == MAX_IMAGE_WORDS)
            return 2;
        bus_store(image, BOOT + 4 * count++, 4, word, 0);
    }
    if (!feof(source) || (count != 64 && count != MAX_IMAGE_WORDS))
        return 2;
    fclose(source);
    struct MiniRV32IMAState state = {.pc = BOOT, .extraflags = 3};
    for (unsigned step = 0; step < MAX_IMAGE_WORDS; ++step) {
        const uint32_t entry_pc = state.pc;
        if (entry_pc < BOOT || entry_pc >= BOOT + 4 * count || entry_pc % 4)
            return 3;
        word = memory_read(image, entry_pc, 4);
        reports = 0;
        if (MiniRV32IMAStep(&state, image, 0, 0, 1) != 0 || reports != 1)
            return 3;
        printf("REF_STEP %08" PRIx32 " %08" PRIx32 " %08" PRIx32 " %08" PRIx32 "\n",
               entry_pc, word, state.pc, reported_trap);
        if (word == 0x0000006f && entry_pc == state.pc && !reported_trap)
            return 0;
    }
    return 3;
}
