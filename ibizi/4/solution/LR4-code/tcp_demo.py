"""ЛР №4: один короткий TCP-обмен только на своём компьютере."""

import socket
import threading

HOST = "127.0.0.1"  # К сервису нельзя подключиться из внешней сети.
PORT = 8766
REQUEST = b"IBIZI TCP demo\n"
RESPONSE = b"OK\n"


def client():
    with socket.create_connection((HOST, PORT), timeout=5) as connection:
        connection.sendall(REQUEST)
        with connection.makefile("rb") as stream:
            reply = stream.readline()
        if reply != RESPONSE:
            raise RuntimeError(f"Неожиданный ответ: {reply!r}")
        print(f"Клиент получил: {reply.decode('ascii').rstrip()}", flush=True)


def main():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.settimeout(5)
        server.bind((HOST, PORT))
        server.listen(1)
        print(f"Сервер слушает {HOST}:{PORT}", flush=True)

        client_errors = []

        def run_client():
            try:
                client()
            except Exception as error:
                client_errors.append(error)

        worker = threading.Thread(target=run_client)
        worker.start()
        connection, (host, port) = server.accept()
        with connection:
            connection.settimeout(5)
            with connection.makefile("rb") as stream:
                request = stream.readline()
            if request != REQUEST:
                raise RuntimeError(f"Неожиданный запрос: {request!r}")
            print(f"Сервер получил от {host}:{port}: {request.decode('ascii').rstrip()}", flush=True)
            connection.sendall(RESPONSE)
        worker.join()
        if client_errors:
            raise client_errors[0]
    print("Проверка: локальный TCP-обмен завершён.")


if __name__ == "__main__":
    main()
