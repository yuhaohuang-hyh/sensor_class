# Makefile for Camera TCP Server

CXX = g++
CXXFLAGS = -std=c++11 -Wall -O2
LDFLAGS = -lpthread

TARGET = camera_server
SOURCES = camera_server.cpp
OBJECTS = $(SOURCES:.cpp=.o)

.PHONY: all clean install

all: $(TARGET)

$(TARGET): $(OBJECTS)
	$(CXX) $(CXXFLAGS) -o $@ $^ $(LDFLAGS)

%.o: %.cpp
	$(CXX) $(CXXFLAGS) -c $< -o $@

clean:
	rm -f $(TARGET) $(OBJECTS)

install:
	sudo cp $(TARGET) /usr/local/bin/
	sudo cp wait_for_camera.sh /usr/local/bin/
	sudo chmod +x /usr/local/bin/wait_for_camera.sh
	sudo cp camera_server.service /etc/systemd/system/
	sudo systemctl daemon-reload
	@echo "Installation complete. Enable with: sudo systemctl enable camera_server.service"

uninstall:
	sudo systemctl stop camera_server.service || true
	sudo systemctl disable camera_server.service || true
	sudo rm -f /usr/local/bin/$(TARGET)
	sudo rm -f /usr/local/bin/wait_for_camera.sh
	sudo rm -f /etc/systemd/system/camera_server.service
	sudo systemctl daemon-reload
	@echo "Uninstallation complete"
