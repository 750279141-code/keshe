# Linux / POSIX build (recommended for the FS6818 target and Linux acceptance)
CC ?= gcc
CFLAGS ?= -std=c11 -D_GNU_SOURCE -O2 -Wall -Wextra -pthread
LDFLAGS ?=
LDLIBS ?= -lpthread -lm

SRC_DIR := src
BUILD_DIR := build
TARGET := $(BUILD_DIR)/geo-term

SRCS := $(wildcard $(SRC_DIR)/*.c)
OBJS := $(patsubst $(SRC_DIR)/%.c,$(BUILD_DIR)/%.o,$(SRCS))

.PHONY: all clean run test sim

all: $(TARGET)

$(TARGET): $(OBJS)
	$(CC) $(LDFLAGS) -o $@ $(OBJS) $(LDLIBS)

$(BUILD_DIR)/%.o: $(SRC_DIR)/%.c | $(BUILD_DIR)
	$(CC) $(CFLAGS) -c $< -o $@

$(BUILD_DIR):
	mkdir -p $(BUILD_DIR)

run: $(TARGET)
	./$(TARGET)

sim: $(TARGET)
	./$(TARGET) --role device --net none

test: $(TARGET)
	python3 tests/run_tests.py

clean:
	rm -f $(OBJS) $(TARGET)
