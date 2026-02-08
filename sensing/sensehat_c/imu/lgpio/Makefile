DIR_OBJ = ./lib
DIR_BIN = ./bin
DIR_Examples = ./examples
DIR_Server = ./server

OBJ_C = $(wildcard ${DIR_OBJ}/*.c ${DIR_Examples}/*.c )
OBJ_O = $(patsubst %.c,${DIR_BIN}/%.o,$(notdir ${OBJ_C}))

# Object files for server (lib only, no examples)
LIB_C = $(wildcard ${DIR_OBJ}/*.c)
LIB_O = $(patsubst %.c,${DIR_BIN}/%.o,$(notdir ${LIB_C}))

TARGET = main
SERVER_TARGET = imu_server
#BIN_TARGET = ${DIR_BIN}/${TARGET}

CC = gcc
CXX = g++

DEBUG = -g -O0 -Wall
CFLAGS += $(DEBUG)
CXXFLAGS += $(DEBUG)

# USELIB = USE_BCM2835_LIB
# USELIB = USE_WIRINGPI_LIB
USELIB = USE_DEV_LIB
DEBUG = -D $(USELIB)
ifeq ($(USELIB), USE_BCM2835_LIB)
    LIB = -lbcm2835 -lm 
else ifeq ($(USELIB), USE_WIRINGPI_LIB)
    LIB = -lwiringPi -lm 
else 
	LIB = -llgpio -lm 
endif

${TARGET}:${OBJ_O}
	$(CC) $(CFLAGS) $(OBJ_O) -o $@ $(LIB)

${SERVER_TARGET}:${LIB_O}
	$(CXX) $(CXXFLAGS) ${DIR_Server}/imu_server.cpp ${LIB_O} -o $@ $(LIB) -I $(DIR_OBJ)

${DIR_BIN}/%.o : $(DIR_Examples)/%.c
	$(CC) $(CFLAGS) -c  $< -o $@ $(LIB) -I $(DIR_OBJ) 

${DIR_BIN}/%.o : $(DIR_OBJ)/%.c
	$(CC) $(CFLAGS) -c  $< -o $@ $(LIB) 
    
${DIR_BIN}/%.o : $(DIR_Config)/%.c
	$(CC) $(CFLAGS) -c  $< -o $@ $(LIB)

all: ${TARGET} ${SERVER_TARGET}

clean :
	rm -f $(DIR_BIN)/*.* 
	rm -f $(TARGET) $(SERVER_TARGET) 
