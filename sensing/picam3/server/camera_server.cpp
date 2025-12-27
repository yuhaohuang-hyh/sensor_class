#include <iostream>
#include <string>
#include <cstring>
#include <unistd.h>
#include <sys/socket.h>
#include <sys/wait.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <arpa/inet.h>
#include <errno.h>
#include <signal.h>
#include <fcntl.h>

#define DEFAULT_PORT 8554
#define CMD_BUFFER_SIZE 256
#define BUFFER_SIZE 65536

volatile sig_atomic_t running = 1;
volatile pid_t camera_pid = -1;

struct CameraConfig {
    int width = 640;
    int height = 480;
    int fps = 30;
    int gop_size = 30;  // I-frame every N frames
};

void signal_handler(int signum) {
    std::cout << "\nReceived signal " << signum << ", shutting down..." << std::endl;
    running = 0;
    if (camera_pid > 0) {
        std::cout << "Killing camera process " << camera_pid << std::endl;
        kill(camera_pid, SIGTERM);
        usleep(100000);  // Wait 100ms
        kill(camera_pid, SIGKILL);  // Force kill if still alive
    }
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

    std::cout << "Camera TCP Server listening on port " << port << std::endl;
    return server_fd;
}

bool parse_config_command(const char* cmd, CameraConfig& config) {
    // Parse CONFIG fps=30 width=640 height=480
    char* cmd_copy = strdup(cmd);
    char* token = strtok(cmd_copy, " ");
    
    if (token && strcmp(token, "CONFIG") == 0) {
        while ((token = strtok(NULL, " "))) {
            char key[32], value[32];
            if (sscanf(token, "%[^=]=%s", key, value) == 2) {
                if (strcmp(key, "fps") == 0) {
                    config.fps = atoi(value);
                } else if (strcmp(key, "width") == 0) {
                    config.width = atoi(value);
                } else if (strcmp(key, "height") == 0) {
                    config.height = atoi(value);
                } else if (strcmp(key, "gop") == 0) {
                    config.gop_size = atoi(value);
                }
            }
        }
        free(cmd_copy);
        return true;
    }
    free(cmd_copy);
    return false;
}

class CameraStreamer {
private:
    CameraConfig config;
    bool streaming = false;
    int camera_pipe = -1;
    pid_t pid = -1;
    uint64_t bytes_sent = 0;
    uint64_t bytes_dropped = 0;

public:
    CameraStreamer(const CameraConfig& cfg) : config(cfg) {}

    ~CameraStreamer() {
        stopStreaming();
    }

    bool startStreaming() {
        if (streaming) {
            std::cerr << "Already streaming" << std::endl;
            return false;
        }

        // Create pipe for camera output
        int pipefd[2];
        if (pipe(pipefd) == -1) {
            perror("pipe failed");
            return false;
        }

        // Fork and exec rpicam-vid
        pid = fork();
        if (pid == -1) {
            perror("fork failed");
            close(pipefd[0]);
            close(pipefd[1]);
            return false;
        }

        if (pid == 0) {
            // Child process - exec rpicam-vid
            close(pipefd[0]);  // Close read end
            
            // Redirect stdout to pipe
            dup2(pipefd[1], STDOUT_FILENO);
            close(pipefd[1]);
            
            // Build command arguments
            char width_str[32], height_str[32], fps_str[32], gop_str[32];
            snprintf(width_str, sizeof(width_str), "%d", config.width);
            snprintf(height_str, sizeof(height_str), "%d", config.height);
            snprintf(fps_str, sizeof(fps_str), "%d", config.fps);
            snprintf(gop_str, sizeof(gop_str), "%d", config.gop_size);
            
            // Execute rpicam-vid with H.264 encoding
            execlp("rpicam-vid", "rpicam-vid",
                   "-t", "0",                    // Run indefinitely
                   "-n",                         // No preview
                   "--codec", "libav",           // Use libav codec
                   "--libav-format", "h264",     // H.264 format
                   "--width", width_str,
                   "--height", height_str,
                   "--framerate", fps_str,
                   "--intra", gop_str,           // GOP size (I-frame interval)
                   "-o", "-",                    // Output to stdout
                   NULL);
            
            // If exec fails
            perror("execlp rpicam-vid failed");
            exit(1);
        }

        // Parent process
        close(pipefd[1]);  // Close write end
        camera_pipe = pipefd[0];
        
        // Set non-blocking mode for reading
        int flags = fcntl(camera_pipe, F_GETFL, 0);
        fcntl(camera_pipe, F_SETFL, flags | O_NONBLOCK);
        
        camera_pid = pid;
        streaming = true;
        bytes_sent = 0;
        bytes_dropped = 0;
        
        // Give the process a moment to start and verify it didn't immediately fail
        usleep(100000);  // 100ms
        int status;
        pid_t result = waitpid(pid, &status, WNOHANG);
        if (result != 0) {
            // Process already exited
            std::cerr << "rpicam-vid failed to start. Check if:" << std::endl;
            std::cerr << "  1. Camera is connected and enabled" << std::endl;
            std::cerr << "  2. rpicam-vid is installed: which rpicam-vid" << std::endl;
            std::cerr << "  3. Try manually: rpicam-vid -t 5000 -o test.h264" << std::endl;
            close(camera_pipe);
            camera_pipe = -1;
            streaming = false;
            camera_pid = -1;
            return false;
        }
        
        std::cout << "Camera streaming started: " << config.width << "x" 
                  << config.height << " @ " << config.fps << " fps" << std::endl;
        return true;
    }

    void stopStreaming() {
        if (!streaming) return;

        streaming = false;
        
        // Kill camera process
        if (pid > 0) {
            std::cout << "Stopping camera process " << pid << std::endl;
            kill(pid, SIGTERM);
            
            // Wait for process to exit with timeout
            int status;
            pid_t result = waitpid(pid, &status, WNOHANG);
            if (result == 0) {
                // Process still running after SIGTERM, wait a bit
                usleep(200000);  // 200ms
                result = waitpid(pid, &status, WNOHANG);
                if (result == 0) {
                    // Still running, force kill
                    std::cout << "Force killing camera process" << std::endl;
                    kill(pid, SIGKILL);
                    waitpid(pid, &status, 0);
                }
            }
            pid = -1;
            camera_pid = -1;
        }
        
        // Close pipe
        if (camera_pipe >= 0) {
            close(camera_pipe);
            camera_pipe = -1;
        }

        std::cout << "Streaming stopped. Sent: " << bytes_sent 
                  << " bytes, dropped: " << bytes_dropped << " bytes" << std::endl;
    }

    ssize_t readAndSend(int client_socket) {
        if (!streaming || camera_pipe < 0) {
            return 0;
        }

        uint8_t buffer[BUFFER_SIZE];
        ssize_t bytes_read = read(camera_pipe, buffer, sizeof(buffer));
        
        if (bytes_read < 0) {
            if (errno == EAGAIN || errno == EWOULDBLOCK) {
                // No data available yet
                return 0;
            }
            perror("read from camera pipe failed");
            return -1;
        }
        
        if (bytes_read == 0) {
            // Camera process ended
            std::cerr << "Camera process ended unexpectedly" << std::endl;
            return -1;
        }

        // Send to client with non-blocking mode
        ssize_t total_sent = 0;
        while (total_sent < bytes_read && streaming) {
            int flags = (total_sent == 0) ? (MSG_NOSIGNAL | MSG_DONTWAIT) : MSG_NOSIGNAL;
            ssize_t sent = send(client_socket, buffer + total_sent, 
                               bytes_read - total_sent, flags);
            
            if (sent < 0) {
                if (errno == EAGAIN || errno == EWOULDBLOCK) {
                    // Client too slow, drop remaining data
                    bytes_dropped += (bytes_read - total_sent);
                    if (bytes_dropped % 100000 == 0) {
                        std::cout << "Dropped " << bytes_dropped << " bytes total" << std::endl;
                    }
                    return total_sent;
                } else if (errno == EPIPE || errno == ECONNRESET) {
                    // Client disconnected
                    return -1;
                } else {
                    perror("send error");
                    return -1;
                }
            }
            
            total_sent += sent;
        }
        
        bytes_sent += total_sent;
        return total_sent;
    }

    bool isStreaming() const { return streaming; }
    int getCameraPipe() const { return camera_pipe; }
    
    void updateConfig(const CameraConfig& cfg) {
        if (!streaming) {
            config = cfg;
        }
    }
};

void handle_client(int client_socket, CameraStreamer& streamer) {
    char cmd_buffer[CMD_BUFFER_SIZE];
    CameraConfig config;
    
    // Set TCP_NODELAY for low latency
    int flag = 1;
    setsockopt(client_socket, IPPROTO_TCP, TCP_NODELAY, &flag, sizeof(int));

    // Send welcome message
    const char* welcome = "OK\n";
    send(client_socket, welcome, strlen(welcome), 0);

    while (running) {
        fd_set readfds;
        struct timeval tv;
        FD_ZERO(&readfds);
        FD_SET(client_socket, &readfds);
        
        int max_fd = client_socket;
        
        // Also monitor camera pipe if streaming
        if (streamer.isStreaming() && streamer.getCameraPipe() >= 0) {
            FD_SET(streamer.getCameraPipe(), &readfds);
            if (streamer.getCameraPipe() > max_fd) {
                max_fd = streamer.getCameraPipe();
            }
        }
        
        // Short timeout
        tv.tv_sec = 0;
        tv.tv_usec = streamer.isStreaming() ? 10000 : 100000;

        int activity = select(max_fd + 1, &readfds, NULL, NULL, &tv);
        
        if (activity < 0 && errno != EINTR) {
            perror("select error");
            break;
        }

        // Check for incoming commands
        if (activity > 0 && FD_ISSET(client_socket, &readfds)) {
            int valread = recv(client_socket, cmd_buffer, CMD_BUFFER_SIZE - 1, MSG_DONTWAIT);
            
            if (valread <= 0) {
                std::cout << "Client disconnected" << std::endl;
                break;
            }

            cmd_buffer[valread] = '\0';
            
            // Remove newline characters
            char* newline = strchr(cmd_buffer, '\n');
            if (newline) *newline = '\0';
            newline = strchr(cmd_buffer, '\r');
            if (newline) *newline = '\0';

            // Parse commands
            if (strcmp(cmd_buffer, "START") == 0) {
                if (streamer.startStreaming()) {
                    std::cout << "Started streaming" << std::endl;
                } else {
                    const char* response = "ERROR: Failed to start streaming\n";
                    send(client_socket, response, strlen(response), 0);
                }
            }
            else if (strcmp(cmd_buffer, "STOP") == 0) {
                streamer.stopStreaming();
                const char* response = "OK\n";
                send(client_socket, response, strlen(response), 0);
                std::cout << "Stopped streaming" << std::endl;
            }
            else if (strncmp(cmd_buffer, "CONFIG", 6) == 0) {
                if (parse_config_command(cmd_buffer, config)) {
                    streamer.updateConfig(config);
                    const char* response = "OK\n";
                    send(client_socket, response, strlen(response), 0);
                    std::cout << "Config updated" << std::endl;
                } else {
                    const char* response = "ERROR: Invalid CONFIG command\n";
                    send(client_socket, response, strlen(response), 0);
                }
            }
            else if (strcmp(cmd_buffer, "DISCONNECT") == 0) {
                std::cout << "Client requested disconnect" << std::endl;
                break;
            }
            else if (valread > 0) {
                std::cout << "Unknown command: " << cmd_buffer << std::endl;
                const char* response = "ERROR: Unknown command\n";
                send(client_socket, response, strlen(response), 0);
            }
        }

        // Read from camera and send to client if streaming
        if (activity > 0 && streamer.isStreaming() && streamer.getCameraPipe() >= 0) {
            if (FD_ISSET(streamer.getCameraPipe(), &readfds)) {
                ssize_t result = streamer.readAndSend(client_socket);
                if (result < 0) {
                    std::cerr << "Error streaming data" << std::endl;
                    break;
                }
            }
        }
    }

    streamer.stopStreaming();
    close(client_socket);
}

int main(int argc, char* argv[]) {
    int port = DEFAULT_PORT;
    
    // Parse command line arguments
    if (argc > 1) {
        port = atoi(argv[1]);
        if (port <= 0 || port > 65535) {
            std::cerr << "Invalid port number. Using default " << DEFAULT_PORT << std::endl;
            port = DEFAULT_PORT;
        }
    }

    // Set up signal handlers
    signal(SIGINT, signal_handler);
    signal(SIGTERM, signal_handler);
    signal(SIGCHLD, SIG_IGN);  // Prevent zombie processes

    // Check if rpicam-vid is available (warning only)
    if (system("which rpicam-vid > /dev/null 2>&1") != 0) {
        std::cerr << "Warning: rpicam-vid not found in PATH" << std::endl;
        std::cerr << "If streaming fails, install with: sudo apt install libcamera-apps" << std::endl;
    } else {
        std::cout << "Camera initialized (using rpicam-vid)" << std::endl;
    }

    int server_fd = setup_server_socket(port);
    if (server_fd < 0) {
        return 1;
    }

    std::cout << "Waiting for client connection..." << std::endl;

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

            std::cout << "Client connected from " 
                     << inet_ntoa(client_addr.sin_addr) << ":" 
                     << ntohs(client_addr.sin_port) << std::endl;

            CameraConfig config;
            CameraStreamer streamer(config);
            handle_client(client_socket, streamer);
            
            std::cout << "Client disconnected. Waiting for new connection..." << std::endl;
        }
    }

    close(server_fd);
    std::cout << "Server shutdown" << std::endl;
    return 0;
}
