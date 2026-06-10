import socket
import threading
import struct
import pygame
import json
import time
from common import hash_id_to_port


class AnyDeskClient:
    def __init__(self):
        self.target_id = None
        self.target_port = None
        self.target_ip = None
        self.running = True
        self.socket = None

    def listen_for_hosts(self):
        """Слушает широковещательные сообщения от хостов в сети"""
        listen_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        listen_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listen_socket.bind(('', 37020))
        listen_socket.settimeout(1)

        print("🔍 Поиск доступных хостов в сети...")
        hosts = {}

        while self.running and self.target_id is None:
            try:
                data, addr = listen_socket.recvfrom(1024)
                message = json.loads(data.decode())

                if message['type'] == 'announce':
                    hosts[message['id']] = {
                        'ip': addr[0],
                        'port': message['port']
                    }
                    print(f"📡 Найден хост: {message['id']} (IP: {addr[0]})")

            except socket.timeout:
                pass

        return hosts

    def find_host_by_id(self, target_id):
        """Ищет хост с указанным ID в локальной сети"""
        print(f"🔍 Ищу хост с ID {target_id}...")

        discovery_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        discovery_socket.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        discovery_socket.settimeout(3)

        # Шлём запрос: "Кто имеет ID X?"
        query = json.dumps({'type': 'query', 'id': target_id})

        for _ in range(5):  # 5 попыток
            discovery_socket.sendto(query.encode(), ('255.255.255.255', 37020))

            try:
                data, addr = discovery_socket.recvfrom(1024)
                response = json.loads(data.decode())

                if response['type'] == 'response' and response['id'] == target_id:
                    print(f"✅ Хост найден! IP: {addr[0]}, Порт: {response['port']}")
                    return addr[0], response['port']

            except socket.timeout:
                continue

        print("❌ Хост не найден в сети")
        return None, None

    def receive_screen(self):
        """Принимает и показывает экран хоста"""
        screen = pygame.display.set_mode((1024, 768))
        pygame.display.set_caption(f"AnyDesk - подключен к {self.target_id}")
        clock = pygame.time.Clock()

        while self.running:
            try:
                # Принимаем размер изображения
                raw_size = self.socket.recv(4)
                if not raw_size:
                    break

                img_size = struct.unpack(">L", raw_size)[0]

                # Принимаем изображение
                data = b""
                while len(data) < img_size:
                    packet = self.socket.recv(4096)
                    if not packet:
                        break
                    data += packet

                # Показываем изображение
                from PIL import Image
                import io

                img = Image.open(io.BytesIO(data))
                img = img.resize((1024, 768))

                # Конвертируем для pygame
                mode = img.mode
                size = img.size
                img_data = img.tobytes()
                surface = pygame.image.fromstring(img_data, size, mode)
                screen.blit(surface, (0, 0))
                pygame.display.flip()
                clock.tick(30)  # Ограничиваем до 30 FPS

            except Exception as e:
                print(f"Ошибка приёма: {e}")
                break

    def connect(self, target_id):
        """Подключается к хосту по ID"""
        self.target_id = target_id

        # Ищем хост в сети
        ip, port = self.find_host_by_id(target_id)
        if not ip:
            return False

        # Подключаемся
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            self.socket.connect((ip, port))
            print(f"✅ Подключено к {ip}:{port}")

            # Запускаем приём экрана
            pygame.init()
            receive_thread = threading.Thread(target=self.receive_screen)
            receive_thread.start()

            # Обработка ввода
            return self.handle_input()

        except Exception as e:
            print(f"❌ Ошибка подключения: {e}")
            return False

    def handle_input(self):
        """Обрабатывает мышь и клавиатуру на клиенте"""
        while self.running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                    return

                # Здесь будет отправка команд на хост
                # (пока просто заглушка)

        return True


def main():
    print("\n" + "=" * 40)
    print("🎮 ANYDESK CLIENT")
    print("=" * 40)

    target_id = input("\nВведите ID хоста (формат XXXX-XXXX): ").strip()

    client = AnyDeskClient()
    success = client.connect(target_id)

    if not success:
        print("Не удалось подключиться")


if __name__ == "__main__":
    main()