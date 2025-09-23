import socket # for socket programming
import threading # for each connection thread
import sys # for command line arguments

# function to handle each connection
def handle_connection(connection_socket, address):
    # actions for each connection
    while True:
        # recieve data in bytes
        data = connection_socket.recv(1024)

        # decode the received data to string and print out
        message = data.decode()
        print("Got message from", address, ":", message)

        # convert it to uppercase and send back
        connection_socket.send(message.upper().encode())

        # stop checking messages and break
        if message == "close":
            break
    connection_socket.close()


# create a server that listens for connections with argument: port number
def tcp_server(port: int):
    # create a listening socket
    s = socket.socket()

    # bind it to a port
    s.bind(("", port))

    # keep listening
    s.listen(10)
    while True:
        # accept connection request
        connection_socket, address = s.accept()
        print("[server] Got connection from", address)

        # create a thread to handle the accepted client
        thread = threading.Thread(target=handle_connection, args=(connection_socket, address), daemon=True)
        thread.start() # start the thread


# Client side with arguments: host address and port number
def tcp_client(address: str, port: int):

    # create a socket
    s = socket.socket()

    # connect to the server using the known listening port
    s.connect((address, port))

    # keep getting user input
    while True:
        message = input("> ")

        # encode the message to bytes and send using the socket
        s.send(message.encode())

        # print replies from server
        data = s.recv(1024)
        print(data.decode())

        if message == "close":
            break

    s.close()

# main function to choose a function and handle arguments
def main():
    # check for port argument
    if len(sys.argv) > 1:
        try:
            # use provided port
            port = int(sys.argv[1])
        # invalid type
        except ValueError:
            print("Invalid port ", sys.argv[1], ". Falling back to default 4545.")
            port = 4545
    else:
        port = 4545

    # choose function
    print("[1] help   \n[2] myip \n[3] myport \n[4] connect <destination> <port no> \n[5] list \n[6] terminate <connection id> \n[7] send <connection id> <message> \n[8] exit")
    choice = input("Enter a # from 1-8: ")
    
    # 1. help
    if choice == "1":
        print("")
    # 2. myip
    elif choice == "2":
        print("")
    # 3. myport
    elif choice == "3":
        print("")
    # 4. connect <destination> <port no>
    elif choice == "4":
        print("")
    # 5. list
    elif choice == "5":
        print("")
    # 6. terminate <connection id>
    elif choice == "6":
        print("")
    # 7. send <connection id> <message>
    elif choice == "7":
        print("")
    # 8. exit
    elif choice == "8":
        print("")
    else:
        print("Invalid selection. Please try again.")

if __name__ == "__main__":
    main()
