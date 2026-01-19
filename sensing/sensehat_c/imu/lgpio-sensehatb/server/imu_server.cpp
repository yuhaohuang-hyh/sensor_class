#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <arpa/inet.h>
#include <errno.h>
#include <time.h>
#include <signal.h>

extern "C" {
    #include "../ICM20948.h"
}

#define DEFAULT_PORT 8765
#define BUFFER_SIZE 512
#define CMD_BUFFER_SIZE 64

volatile sig_atomic_t running = 1;

void signal_handler(int signum) {
    running = 0;
}

long long get_timestamp_ms() {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (long long)ts.tv_sec * 1000 + ts.tv_nsec / 1000000;
}

int setup_server_socket(int port) {
    int server_fd;
    struct sockaddr_in address;
    int opt = 1;

    // Create socket
    if ((server_fd = socket(AF_INET, SOCK_STREAM, 0)) == 0) {
        perror("socket failed");
        return -1;
    }

    // Set socket options
    if (setsockopt(server_fd, SOL_SOCKET, SO_REUSEADDR, &opt, sizeof(opt))) {
        perror("setsockopt SO_REUSEADDR failed");
        close(server_fd);
        return -1;
    }

    // Bind
    address.sin_family = AF_INET;
    address.sin_addr.s_addr = INADDR_ANY;
    address.sin_port = htons(port);

    if (bind(server_fd, (struct sockaddr *)&address, sizeof(address)) < 0) {
        perror("bind failed");
        close(server_fd);
        return -1;
    }

    // Listen
    if (listen(server_fd, 1) < 0) {
        perror("listen failed");
        close(server_fd);
        return -1;
    }

    printf("IMU TCP Server (ICM20948/SenseHat-B) listening on port %d\n", port);
    return server_fd;
}

void handle_client(int client_socket) {
    char cmd_buffer[CMD_BUFFER_SIZE];
    char json_buffer[BUFFER_SIZE];
    int streaming = 0;
    
    // Set TCP_NODELAY for low latency
    int flag = 1;
    setsockopt(client_socket, IPPROTO_TCP, TCP_NODELAY, &flag, sizeof(int));

    // Send welcome message
    const char *welcome = "OK\n";
    send(client_socket, welcome, strlen(welcome), 0);

    while (running) {
        fd_set readfds;
        struct timeval tv;
        FD_ZERO(&readfds);
        FD_SET(client_socket, &readfds);
        
        // Short timeout to check for commands while streaming
        tv.tv_sec = 0;
        tv.tv_usec = streaming ? 1000 : 100000; // 1ms when streaming, 100ms when idle

        int activity = select(client_socket + 1, &readfds, NULL, NULL, &tv);
        
        if (activity < 0 && errno != EINTR) {
            perror("select error");
            break;
        }

        // Check for incoming commands
        if (activity > 0 && FD_ISSET(client_socket, &readfds)) {
            int valread = recv(client_socket, cmd_buffer, CMD_BUFFER_SIZE - 1, MSG_DONTWAIT);
            
            if (valread <= 0) {
                printf("Client disconnected\n");
                break;
            }

            cmd_buffer[valread] = '\0';
            
            // Remove newline characters
            char *newline = strchr(cmd_buffer, '\n');
            if (newline) *newline = '\0';
            newline = strchr(cmd_buffer, '\r');
            if (newline) *newline = '\0';

            // Parse commands
            if (strcmp(cmd_buffer, "START") == 0) {
                streaming = 1;
                printf("Started streaming\n");
            }
            else if (strcmp(cmd_buffer, "STOP") == 0) {
                streaming = 0;
                const char *response = "OK\n";
                send(client_socket, response, strlen(response), 0);
                printf("Stopped streaming\n");
            }
            else if (strcmp(cmd_buffer, "DISCONNECT") == 0) {
                printf("Client requested disconnect\n");
                break;
            }
            else if (valread > 0) {
                printf("Unknown command: %s\n", cmd_buffer);
                const char *response = "ERROR: Unknown command\n";
                send(client_socket, response, strlen(response), 0);
            }
        }

        // Stream IMU data if active
        if (streaming) {
            IMU_ST_ANGLES_DATA angles;
            IMU_ST_SENSOR_DATA gyro;
            IMU_ST_SENSOR_DATA accel;
            IMU_ST_SENSOR_DATA magn;
            
            // Get IMU data
            imuDataGet(&angles, &gyro, &accel, &magn);
            long long ts = get_timestamp_ms();

            // Format as compact JSON (no temperature for ICM20948)
            int len = snprintf(json_buffer, BUFFER_SIZE,
                "{\"ts\":%lld,\"r\":%.2f,\"p\":%.2f,\"y\":%.2f,"
                "\"ax\":%d,\"ay\":%d,\"az\":%d,"
                "\"gx\":%d,\"gy\":%d,\"gz\":%d,"
                "\"mx\":%d,\"my\":%d,\"mz\":%d}\n",
                ts, angles.fRoll, angles.fPitch, angles.fYaw,
                accel.s16X, accel.s16Y, accel.s16Z,
                gyro.s16X, gyro.s16Y, gyro.s16Z,
                magn.s16X, magn.s16Y, magn.s16Z);

            // Send data
            int sent = send(client_socket, json_buffer, len, MSG_NOSIGNAL);
            if (sent < 0) {
                perror("send failed");
                break;
            }
        }
    }

    close(client_socket);
}

int main(int argc, char *argv[]) {
    int port = DEFAULT_PORT;
    
    // Parse command line arguments
    if (argc > 1) {
        port = atoi(argv[1]);
        if (port <= 0 || port > 65535) {
            fprintf(stderr, "Invalid port number. Using default %d\n", DEFAULT_PORT);
            port = DEFAULT_PORT;
        }
    }

    // Set up signal handlers
    signal(SIGINT, signal_handler);
    signal(SIGTERM, signal_handler);

    // Initialize IMU (ICM20948) once at startup
    printf("Initializing IMU (ICM20948)...\n");
    IMU_EN_SENSOR_TYPE sensorType;
    imuInit(&sensorType);
    
    if (sensorType == IMU_EN_SENSOR_TYPE_ICM20948) {
        printf("IMU (ICM20948) initialized successfully\n");
    } else {
        fprintf(stderr, "Failed to detect ICM20948 sensor\n");
        return 1;
    }
    
    usleep(100000); // Give IMU time to stabilize

    int server_fd = setup_server_socket(port);
    if (server_fd < 0) {
        return 1;
    }

    printf("Waiting for client connection...\n");

    while (running) {
        struct sockaddr_in client_addr;
        socklen_t client_len = sizeof(client_addr);
        
        // Accept with timeout to check running flag
        fd_set readfds;
        struct timeval tv;
        FD_ZERO(&readfds);
        FD_SET(server_fd, &readfds);
        tv.tv_sec = 1;
        tv.tv_usec = 0;

        int activity = select(server_fd + 1, &readfds, NULL, NULL, &tv);
        
        if (activity < 0 && errno != EINTR) {
            perror("select error");
            break;
        }

        if (activity > 0) {
            int client_socket = accept(server_fd, (struct sockaddr *)&client_addr, &client_len);
            if (client_socket < 0) {
                if (errno != EINTR) {
                    perror("accept failed");
                }
                continue;
            }

            printf("Client connected from %s:%d\n", 
                   inet_ntoa(client_addr.sin_addr), 
                   ntohs(client_addr.sin_port));

            handle_client(client_socket);
            
            printf("Client disconnected. Waiting for new connection...\n");
        }
    }

    close(server_fd);
    printf("Server shutdown\n");
    return 0;
}
