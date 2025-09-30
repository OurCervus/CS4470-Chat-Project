import socket # for socket programming
import threading # for each connection thread
import sys # for command line arguments

connections = {}   # Placeholder to keep list format consistent
lock = threading.Lock()
_next_conn_id = 1  # variable to assign unique connection IDs

LISTEN_PORT = None # placeholder for our listening port
MY_IP = None # placeholder for our IP address

# Get the next connection ID
def get_next_conn_id():
    global _next_conn_id
    with lock:
        conn_id = _next_conn_id
        _next_conn_id += 1
    return conn_id

# Add a new connection and return its ID
def add_connection(sock, ip, port, outgoing):
    conn_id = get_next_conn_id()
    with lock:
        # Store the connection details in a dictionary
        connections[conn_id] = {
            'socket': sock,
            'ip': ip,
            'port': port,
            'peer_port': port,
            'outgoing': outgoing
        }
    return conn_id

# Find a connection by its ID
def find_connection_by_id(conn_id):
    with lock:
        return connections.get(conn_id)

# Remove a connection by its ID
def remove_connection(conn_id):
    entry = None
    with lock:
        entry = connections.pop(conn_id, None)
    if entry:
        try:
            entry["socket"].close()
        except Exception:
            pass

# Get our own IP address
def get_my_ip():
    """Get the local IP address."""
    # the arguments speed up the start of the python program without DNS lookup delays
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        # No packets are actually sent
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"
    finally:
        s.close()

# Check if an IP address is valid
def is_valid_ip(ip):
    try:
        # convert the IP address to its binary form
        socket.inet_aton(ip)
        return True
    except OSError:
        return False

# function to handle each connection
def handle_connection(connection_socket, address):
    # - On connect, each side sends a handshake message: "hello <listening port>\n"
    # - Peer listening port is stored in the connections entry as "peer_port"

    # Extract peer IP address
    peer_ip = address[0]

    try:
        while True:
            # receive data from the socket
            data = connection_socket.recv(4096)
            if not data:
                break

            # decode the received data to string and remove leading/trailing whitespace
            text = data.decode().strip()

            # Handshake message received
            if text.startswith("hello "):
                parts = text.split()
                # Expecting exactly two parts: handshake message and "<port>"
                if len(parts) == 2 and parts[1].isdigit():
                    peer_listen_port = int(parts[1])
                    # Update the connection entry with the peer's listening port
                    with lock:
                        for e in connections.values():
                            if e["socket"] is connection_socket:
                                e["peer_port"] = peer_listen_port
                                break
                continue

            # Normal message received
            sender_port = None
            with lock:
                for e in connections.values():
                    if e["socket"] is connection_socket:
                        sender_port = e.get("peer_port", e.get("port"))
                        break

            if sender_port is None:
                # Fallback to socket's peer port if not found in connections
                try:
                    sender_port = connection_socket.getpeername()[1]
                except Exception:
                    sender_port = 0

            print(f"Message received from {peer_ip}: \n"
                  f"Sender's Port: {sender_port}\n"
                  f"Message: \"{text}\"")
    except Exception:
        pass
    finally:
        # Connection closed, remove it
        with lock:
            cid_to_remove = None
            for cid, e in connections.items():
                if e["socket"] is connection_socket:
                    cid_to_remove = cid
                    break
            if cid_to_remove is not None:
                remove_connection(cid_to_remove)

# create a server that listens for connections with argument: port number
def tcp_server(port: int):
    # create a listening socket. arguments help to speed up the start of the python program without DNS lookup delays
    s = socket.socket()

    # bind it to a port
    s.bind(("", port))

    # keep listening
    s.listen(10)

    def accept():
        while True:
                # accept connection request
                connection_socket, address = s.accept()
                # Extract peer IP and port from address tuple
                peer_ip, peer_sock_port = address[0], address[1]

                # refuse connection if we already have 3 connections
                with lock:
                    if len(connections) >= 3:
                        try:
                            connection_socket.send("Error Maximum connections reached.\n".encode())
                        except Exception:
                            pass
                        print("Refused connection from ", address, ": maximum connections reached.")
                        continue

                add_connection(connection_socket, peer_ip, peer_sock_port, outgoing=False)
                
                # handshake: tell peer our listening port
                try:
                    connection_socket.send(f"hello {LISTEN_PORT}\n".encode())
                except Exception:
                    pass
                
                # create a thread to handle the connection
                threading.Thread(target=handle_connection, args=(connection_socket, address), daemon=True).start()
                print("The connection to peer ", peer_ip, " is successfully established;")

    # create a thread to handle the accepted client
    thread = threading.Thread(target=accept, daemon=True)
    thread.start() # start the thread


# Client side with arguments: host address and port number
def tcp_client(address: str, port: int):
    if not is_valid_ip(address):
        print("Error: Invalid IP address.")
        return None

    # Disallow self-connection
    if address == MY_IP and port == LISTEN_PORT:
        print("Error: Self-connection is not allowed.")
        return None

    # Duplicate check
    with lock:
        for e in connections.values():
            if e["ip"] == address and e.get("peer_port", e.get("port")) == port:
                print("Error: Duplicate connection.")
                return None
    
    with lock:
        if len(connections) >= 3:
            print("Error: Maximum connections reached.")
            return None

    try:
        s = socket.socket()
        s.connect((address, port))
    except Exception as e:
        print(f"Error: Failed to connect to {address}:{port} ({e}).")
        try:
            s.close()
        except Exception:
            pass
        return None

    conn_id = add_connection(s, address, port, outgoing=True)

    threading.Thread(target=handle_connection, args=(s, (address, port)), daemon=True).start()

    # Tell peer our listening port right away
    try:
        s.send(f"hello {LISTEN_PORT}\n".encode())
    except Exception:
        pass

    print(f"The connection to peer {address} is successfully established;")
    return conn_id

#4 connect <destination> <port no>
def do_connect(cmd_parts):
    if len(cmd_parts) != 3 or not cmd_parts[2].isdigit():
        print("Usage: connect <destination> <port>")
        return
    dest = cmd_parts[1]
    port = int(cmd_parts[2])
    tcp_client(dest, port)

#7 send <connection id> <message>
def do_send(line):
    # parse the command line
    pieces = line.split(maxsplit=2)
    if len(pieces) < 3 or not pieces[1].isdigit():
        print("Usage: send <connection id> <message>")
        return
    cid = int(pieces[1])
    msg = pieces[2]
    msg = msg[:100]

    entry = find_connection_by_id(cid)
    if not entry:
        print("Error: Invalid connection id.")
        return

    try:
        entry["socket"].send((msg + "\n").encode())
        print(f"Message sent to {cid}")
    except Exception as e:
        print(f"Error: Failed to send to {cid} ({e}).")

# main function to choose a function and handle arguments
def main():
    global LISTEN_PORT, MY_IP

    # check command line arguments for port number (if any)
    if len(sys.argv) > 1:
        try:
            LISTEN_PORT = int(sys.argv[1])
        except ValueError:
            print("Invalid port", sys.argv[1], ". Falling back to default 4545.")
            LISTEN_PORT = 4545
    else:
        LISTEN_PORT = 4545

    """Shell interface with limited commands."""
    MY_IP = get_my_ip()

    tcp_server(LISTEN_PORT)
    while True:
        cmd = input(">> ").strip()
        if not cmd:
            continue

        # 1. help
        if cmd.lower().startswith("help"):
            print(">> ")
        # 2. myip
        elif cmd.lower().startswith("myip"):
            print("")
        # 3. myport
        elif cmd.lower().startswith("myport"):
            print("")
        # 4. connect <destination> <port no>
        elif cmd.lower().startswith("connect "):
            do_connect(cmd.split())
        # 5. list     
        elif cmd.lower().startswith("list"):
            print("")
        # 6. terminate <connection id>
        elif cmd.lower().startswith("terminate "):
            print("")
        # 7. send <connection id> <message>
        elif cmd.lower().startswith("send "):
            do_send(cmd)
        # 8. exit
        elif cmd.lower().startswith("exit"):
            print("")
            sys.exit(0)
        else:
            print("Invalid command")

if __name__ == "__main__":
    main()

    