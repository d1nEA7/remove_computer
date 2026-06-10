import random
import json
import socket
import threading

def generate_id():
    """Генерирует ID формата 4827-1936"""
    part1 = random.randint(1000, 9999)
    part2 = random.randint(1000, 9999)
    return f"{part1}-{part2}"

def hash_id_to_port(id_string):
    """Превращает ID в порт для уникальности"""
    # Убираем дефис и берём последние 4 цифры как порт
    nums = id_string.replace('-', '')
    return 50000 + int(nums[-4:]) % 10000  # Порт от 50000 до 59999