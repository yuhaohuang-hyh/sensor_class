DIR_BIN = ./bin
DIR_Server = ./server

# Library object files
LIB_C = ICM20948.c
LIB_O = $(patsubst %.c,${DIR_BIN}/%.o,$(LIB_C))

# Demo target
TARGET = ICM20948_DEMO
SERVER_TARGET = imu_server

CC = gcc
CXX = g++

DEBUG = -g -O0 -Wall
CFLAGS += $(DEBUG)
CXXFLAGS += $(DEBUG)

LIB = -llgpio -lm

# Default: build demo
${TARGET}: main.o ICM20948.o
	$(CC) -Wall -o $@ main.o ICM20948.o $(LIB) -std=gnu99

main.o: main.c ICM20948.h
	$(CC) -Wall -c main.c $(LIB) -std=gnu99

ICM20948.o: ICM20948.c ICM20948.h
	$(CC) -Wall -c ICM20948.c $(LIB) -std=gnu99

# Server target: build IMU server
${SERVER_TARGET}: ${DIR_BIN}/ICM20948.o
	$(CXX) $(CXXFLAGS) ${DIR_Server}/imu_server.cpp ${DIR_BIN}/ICM20948.o -o $@ $(LIB) -I .

# Object file rule for server build
${DIR_BIN}/%.o: %.c %.h
	@mkdir -p ${DIR_BIN}
	$(CC) $(CFLAGS) -c $< -o $@ $(LIB)

# Build all targets
all: ${TARGET} ${SERVER_TARGET}

# Server only (convenience target)
server: ${SERVER_TARGET}

clean:
	rm -f main.o ICM20948.o ${TARGET} ${SERVER_TARGET}
	rm -rf ${DIR_BIN}