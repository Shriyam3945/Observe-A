# app/logs/logger.py

from typing import List, Dict
from collections import defaultdict
import datetime

class StreamLogger:
    def __init__(self):
        self.logs: Dict[str, List[str]] = defaultdict(list)
        self.logfile = "stream.log"

    def log(self, session_id: str, message: str):
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_line = f"[{timestamp}] [Session: {session_id}] {message}"
        print(log_line)
        self.logs[session_id].append(log_line)
        with open(self.logfile, 'a') as f:
            f.write(log_line + '\n')

    def get_logs(self, session_id: str):
        # First, try in-memory logs
        logs = self.logs.get(session_id, [])
        if logs:
            return logs

        # If not found, try reading from the log file
        session_logs = []
        try:
            with open(self.logfile, 'r') as f:
                for line in f:
                    if f"[Session: {session_id}]" in line:
                        session_logs.append(line.strip())
        except FileNotFoundError:
            pass

        return session_logs