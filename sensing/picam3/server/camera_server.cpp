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

// Fixed configuration for simplicity and reliability
#define FRAME_WIDTH 640
#define FRAME_HEIGHT 480
#define FRAME_FPS 15
#define GOP_SIZE 15

volatile sig_atomic_t running = 1;
volatile pid_t camera_pid = -1;
int camera_pipe = -1;

void signal_handler(int signum) {
    std::cout << "\nReceived signal " << signum << ", shutting down..." << std::endl;
    running = 0;
}

void cleanup_camera() {
    if (camera_pid > 0) {
        std::cout << "Stopping camera process " << camera_pid << std::endl;
        kill(camera_pid, SIGTERM);
        usleep(200000);  // Wait 200ms
        kill(camera_pid, SIGKILL);  // Force kill
        waitpid(camera_pid, NULL, WNOHANG);
        camera_pid = -1;
    }
    if (camera_pipe >= 0) {
        close(camera_pipe);
        camera_pipe = -1;
    }
}

bool start_camera() {
    // Create pipe for camera output
    int pipefd[2];
    if (pipe(pipefd) == -1) {
        perror("pipe failed");
        return false;
    }

    // Fork and exec rpicam-vid
    pid_t pid = fork();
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
        
        // Execute rpicam-vid with fixed H.264 encoding
        execlp("rpicam-vid", "rpicam-vid",
               "-t", "0",                    // Run indefinitely
               "-n",                         // No preview
               "--rotation", "180",          // Rotate 180 degrees (camera is mounted upside down)
               "--codec", "libav",           // Use libav codec
               "--libav-format", "h264",     // H.264 format
               "--width", "640",
               "--height", "480",
               "--framerate", "15",
               "--intra", "15",              // GOP size (I-frame every 1 second at 15fps)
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
    
    // Give the process a moment to start and verify it didn't immediately fail
    usleep(500000);  // 500ms
    int status;
    pid_t result = waitpid(pid, &status, WNOHANG);
    if (result != 0) {
        // Process already exited
        std::cerr << "rpicam-vid failed to start. Check if:" << std::endl;
        std::cerr << "  1. Camera is connected and enabled" << std::endl;
        std::cerr << "  2. rpicam-vid is installed: which rpicam-vid" << std::endl;
        std::cerr << "  3. No other process is using the camera" << std::endl;
        close(camera_pipe);
        camera_pipe = -1;
        camera_pid = -1;
        return false;
    }
    
    std::cout << "Camera started: " << FRAME_WIDTH << "x" << FRAME_HEIGHT 
              << " @ " << FRAME_FPS << " fps (PID: " << camera_pid << ")" << std::endl;
    return true;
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

void handle_client(int client_socket) {
    char cmd_buffer[CMD_BUFFER_SIZE];
    uint8_t data_buffer[BUFFER_SIZE];
    bool streaming = false;
    uint64_t bytes_sent = 0;
    uint64_t bytes_dropped = 0;
    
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
        if (streaming && camera_pipe >= 0) {
            FD_SET(camera_pipe, &readfds);
            if (camera_pipe > max_fd) {
                max_fd = camera_pipe;
            }
        }
        
        // Short timeout
        tv.tv_sec = 0;
        tv.tv_usec = streaming ? 10000 : 100000;  // 10ms when streaming, 100ms when idle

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
                streaming = true;
                bytes_sent = 0;
                bytes_dropped = 0;
                std::cout << "Started streaming to client" << std::endl;
            }
            else if (strcmp(cmd_buffer, "STOP") == 0) {
                streaming = false;
                const char* response = "OK\n";
                send(client_socket, response, strlen(response), 0);
                std::cout << "Stopped streaming. Sent: " << bytes_sent 
                          << " bytes, dropped: " << bytes_dropped << " bytes" << std::endl;
            }
            else if (strcmp(cmd_buffer, "DISCONNECT") == 0) {
                std::cout << "Client requested disconnect" << std::endl;
                break;
            }
            else if (valread > 0) {
                std::cout << "Unknown command: " << cmd_buffer << std::endl;
                const char* response = "ERROR: Unknown command. Use START, STOP, or DISCONNECT\n";
                send(client_socket, response, strlen(response), 0);
            }
        }

        // Read from camera and either send to client or discard
        if (camera_pipe >= 0) {
            ssize_t bytes_read = read(camera_pipe, data_buffer, sizeof(data_buffer));
            
            if (bytes_read > 0) {
                if (streaming) {
                    // Send to client with non-blocking mode
                    ssize_t total_sent = 0;
                    while (total_sent < bytes_read) {
                        int flags = (total_sent == 0) ? (MSG_NOSIGNAL | MSG_DONTWAIT) : MSG_NOSIGNAL;
                        ssize_t sent = send(client_socket, data_buffer + total_sent, 
                                           bytes_read - total_sent, flags);
                        
                        if (sent < 0) {
                            if (errno == EAGAIN || errno == EWOULDBLOCK) {
                                // Client too slow, drop remaining data
                                bytes_dropped += (bytes_read - total_sent);
                                break;
                            } else if (errno == EPIPE || errno == ECONNRESET) {
                                // Client disconnected
                                std::cout << "Client disconnected during send" << std::endl;
                                goto client_done;
                            } else {
                                perror("send error");
                                goto client_done;
                            }
                        }
                        
                        total_sent += sent;
                    }
                    
                    bytes_sent += total_sent;
                }
                // If not streaming, data is silently discarded (camera keeps running)
            }
            else if (bytes_read == 0) {
                // Camera process ended unexpectedly
                std::cerr << "Camera process ended unexpectedly!" << std::endl;
                break;
            }
            else if (bytes_read < 0 && errno != EAGAIN && errno != EWOULDBLOCK) {
                perror("read from camera pipe failed");
                break;
            }
        }
    }

client_done:
    std::cout << "Client session ended. Total sent: " << bytes_sent 
              << " bytes, dropped: " << bytes_dropped << " bytes" << std::endl;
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

    // Check if rpicam-vid is available
    if (system("which rpicam-vid > /dev/null 2>&1") != 0) {
        std::cerr << "Warning: rpicam-vid not found in PATH" << std::endl;
        std::cerr << "Install with: sudo apt install libcamera-apps" << std::endl;
    }

    // Start camera ONCE at startup
    std::cout << "Starting camera..." << std::endl;
    if (!start_camera()) {
        std::cerr << "Failed to start camera. Exiting." << std::endl;
        return 1;
    }
    
    int server_fd = setup_server_socket(port);
    if (server_fd < 0) {
        cleanup_camera();
        return 1;
    }

    std::cout << "Camera is running. Waiting for client connections..." << std::endl;
    std::cout << "Camera will continue running until server shutdown." << std::endl;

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

        // Drain camera data while waiting for clients (to prevent pipe buffer overflow)
        if (camera_pipe >= 0) {
            uint8_t drain_buffer[BUFFER_SIZE];
            while (read(camera_pipe, drain_buffer, sizeof(drain_buffer)) > 0) {
                // Silently discard
            }
        }

        if (activity > 0 && FD_ISSET(server_fd, &readfds)) {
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

            handle_client(client_socket);
            
            std::cout << "Waiting for new connection..." << std::endl;
        }
    }

    // Cleanup
    close(server_fd);
    cleanup_camera();
    std::cout << "Server shutdown complete" << std::endl;
    return 0;
}
