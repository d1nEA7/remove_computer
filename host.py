import socket
import threading
import mss
import pickle
import struct
from PIL import Image
import io
import time
from common import generate_id, hash_id_to_port


class AnyDeskHost:
    def __init__(self):
        self.id = generate_id()
        self.port = hash_id_to_port(self.id)
        self.clients = []
        self.running = True

    def broadcast_presence(self):
        """Постоянно вещает в локальную сеть: 'Я тут, мой ID такой-то'"""
        broadcast_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        broadcast_socket.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)

        message = json.dumps({
            'type': 'announce',
            'id': self.id,
            'port': self.port
        })

        while self.running:
            # Шлём широковещательное сообщение каждые 2 секунды
            broadcast_socket.sendto(message.encode(), ('255.255.255.255', 37020))
            time.sleep(2)

    def handle_client(self, conn, addr):
        """Обрабатывает подключившегося клиента (передаёт экран)"""
        print(f"Клиент подключился: {addr}")

        with mss.mss() as sct:
            monitor = sct.monitors[1]

            while self.running:
                try:
                    # Делаем скриншот
                    screenshot = sct.grab(monitor)
                    img = Image.frombytes("RGB", screenshot.size, screenshot.bgra, "raw", "BGRX")

                    # Сжимаем в JPEG
                    buffer = io.BytesIO()
                    img.save(buffer, format='JPEG', quality=60)
                    data = buffer.getvalue()

                    # Отправляем
                    conn.sendall(struct.pack(">L", len(data)) + data)

                except Exception as e:
                    print(f"Ошибка: {e}")
                    break

        conn.close()

    def start(self):
        """Запускает хост"""
        print(f"\n{'=' * 40}")
        print(f"🖥️  Ваш ID для подключения: {self.id}")
        print(f"📡 Порт: {self.port}")
        print(f"{'=' * 40}\n")
        print("Ожидание подключения...")

        # Запускаем вещание в сеть
        broadcaster = threading.Thread(target=self.broadcast_presence, daemon=True)
        broadcaster.start()

        # Основной TCP сервер
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind(('0.0.0.0', self.port))
        server.listen(5)

        while self.running:
            try:
                conn, addr = server.accept()
                client_thread = threading.Thread(target=self.handle_client, args=(conn, addr))
                client_thread.start()
            except Exception as e:
                print(f"Ошибка: {e}")

        server.close()

    def stop(self):
        self.running = False


if __name__ == "__main__":
    host = AnyDeskHost()
    try:
        host.start()
    except KeyboardInterrupt:
        print("\nЗавершение работы...")
        host.stop()