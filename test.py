# ssh_manager.py
import paramiko
import time
import threading
from concurrent.futures import ThreadPoolExecutor
from collections import OrderedDict

class SSHManager:
    def __init__(self, max_connections=120, timeout=20):
        self.max_connections = max_connections
        self.timeout = timeout
        self.clients = OrderedDict()
        self.lock = threading.Lock()
        self.username = None
        self.password = None

    def get_client(self, host):
        with self.lock:
            if host in self.clients:
                try:
                    self.clients[host].exec_command('echo 1', timeout=6)
                    self.clients.move_to_end(host)
                    return self.clients[host]
                except:
                    self._close_client(host)

        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())

        try:
            ssh.connect(
                host,
                username=self.username,
                password=self.password,
                timeout=15,
                banner_timeout=25,
                auth_timeout=25,
                allow_agent=False,
                look_for_keys=False
            )
            with self.lock:
                self.clients[host] = ssh
                if len(self.clients) > self.max_connections:
                    self._close_client(next(iter(self.clients)))
            print(f"✅ SSH Connected: {host} | Pool: {len(self.clients)}")
            return ssh
        except Exception as e:
            print(f"❌ SSH Failed {host}: {str(e)[:80]}")
            return None

    def _close_client(self, host):
        if host in self.clients:
            try:
                self.clients[host].close()
            except:
                pass
            del self.clients[host]

    def execute(self, host, command, timeout=45):
        for attempt in range(2):  # Kurangi retry
            ssh = self.get_client(host)
            if not ssh:
                time.sleep(0.5)
                continue
            try:
                stdin, stdout, stderr = ssh.exec_command(command, timeout=timeout)
                exit_status = stdout.channel.recv_exit_status()
                output = stdout.read().decode('utf-8', errors='ignore').strip()
                error = stderr.read().decode('utf-8', errors='ignore').strip()
                return output, (f"Error {exit_status}: {error}" if exit_status != 0 and error else None)
            except:
                self._close_client(host)
        return None, "Timeout / Failed"

# Global
ssh_manager = SSHManager()
