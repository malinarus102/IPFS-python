import hashlib
import time
import subprocess
import httpx
NODE1_URL = "http://localhost:8000"
NODE2_URL = "http://localhost:8001"

def wait_for_node(url, timeout=60):
    start = time.time()
    while time.time() - start < timeout:
        try:
            response = httpx.get(f"{url}/docs", timeout=2)
            if response.status_code == 200:
                return
        except httpx.HTTPError:
            pass
        time.sleep(2)
    raise TimeoutError(f"Узел {url} не запустился")


def calculate_hash(data):
    return hashlib.sha256(data).hexdigest()

def run_docker_test():
    original_data = (
        b"Integration test for simplified IPFS storage with PostgreSQL!"
    )
    node1_stopped = False
    try:
        wait_for_node(NODE1_URL)
        wait_for_node(NODE2_URL)
        print("Оба узла доступны.")
        response = httpx.put(
            f"{NODE1_URL}/files",
            files={
                "file": (
                    "integration_test.txt",
                    original_data,
                    "text/plain"
                )
            },
            timeout=30
        )
        response.raise_for_status()
        cid = response.json()["cid"]
        print(f"Файл загружен. CID: {cid}")
        subprocess.run(
            ["docker", "stop", "ipfs-node-1"],
            check=True
        )
        node1_stopped = True
        print("Первый узел остановлен.")
        wait_for_node(NODE2_URL)
        response = httpx.get(
            f"{NODE2_URL}/files/{cid}",
            timeout=30
        )
        response.raise_for_status()
        downloaded_data = response.content
        print("Файл успешно скачан со второго узла!")
        original_hash = calculate_hash(original_data)
        downloaded_hash = calculate_hash(downloaded_data)
        print(f"Хеш исходного файла: {original_hash}")
        print(f"Хеш скачанного файла: {downloaded_hash}")
        assert original_hash == downloaded_hash, (
            "Содержимое файлов не совпадает!"
        )
        print("Хеши совпадают!")
        print("Интеграционный тест пройден!")
    finally:
        if node1_stopped:
            subprocess.run(
                ["docker", "start", "ipfs-node-1"],
                check=True
            )
            print("Первый узел снова запущен.")

if __name__ == "__main__":
    run_docker_test()
