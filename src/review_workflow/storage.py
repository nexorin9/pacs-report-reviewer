"""Storage module for persisting review sessions."""

import json
from pathlib import Path
from typing import Dict, List, Optional

from .session_manager import ReviewSession, SessionManager


class Storage:
    """Handles persistence of review sessions to JSON files."""

    def __init__(self, storage_dir: str = "data/sessions"):
        """Initialize storage.

        Args:
            storage_dir: Directory to store session files.
        """
        self.storage_dir = Path(storage_dir)
        self.sessions_file = self.storage_dir / "sessions.json"

    def ensure_storage_dir(self) -> None:
        """Create storage directory if it doesn't exist."""
        self.storage_dir.mkdir(parents=True, exist_ok=True)

    def save_session(self, session: ReviewSession) -> None:
        """Save a single session to storage.

        Args:
            session: The session to save.
        """
        self.ensure_storage_dir()
        sessions = self.load_all_sessions()
        sessions[session.session_id] = session.to_dict()
        self._write_sessions(sessions)

    def load_session(self, session_id: str) -> Optional[ReviewSession]:
        """Load a single session by ID.

        Args:
            session_id: The session ID to load.

        Returns:
            The session if found, None otherwise.
        """
        sessions = self.load_all_sessions()
        data = sessions.get(session_id)
        if data is None:
            return None
        return ReviewSession.from_dict(data)

    def load_all_sessions(self) -> Dict[str, dict]:
        """Load all sessions from storage.

        Returns:
            Dictionary mapping session_id to session data.
        """
        if not self.sessions_file.exists():
            return {}
        try:
            with open(self.sessions_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                if not isinstance(data, dict):
                    return {}
                return data
        except (json.JSONDecodeError, IOError):
            return {}

    def delete_session(self, session_id: str) -> bool:
        """Delete a session from storage.

        Args:
            session_id: The session ID to delete.

        Returns:
            True if session was deleted, False if not found.
        """
        sessions = self.load_all_sessions()
        if session_id not in sessions:
            return False
        del sessions[session_id]
        self._write_sessions(sessions)
        return True

    def save_manager(self, manager: SessionManager) -> None:
        """Save all sessions from a session manager.

        Args:
            manager: The session manager containing sessions to save.
        """
        self.ensure_storage_dir()
        sessions = {}
        for session in manager.get_all_sessions():
            sessions[session.session_id] = session.to_dict()
        self._write_sessions(sessions)

    def load_manager(self) -> SessionManager:
        """Load all sessions into a new session manager.

        Returns:
            A new SessionManager with loaded sessions.
        """
        manager = SessionManager()
        sessions = self.load_all_sessions()
        for session_data in sessions.values():
            session = ReviewSession.from_dict(session_data)
            manager.save_session(session)
        return manager

    def _write_sessions(self, sessions: Dict[str, dict]) -> None:
        """Write sessions dictionary to file.

        Args:
            sessions: Dictionary of session data.
        """
        with open(self.sessions_file, "w", encoding="utf-8") as f:
            json.dump(sessions, f, indent=2, ensure_ascii=False)

    def get_session_count(self) -> int:
        """Get total number of stored sessions.

        Returns:
            Number of stored sessions.
        """
        sessions = self.load_all_sessions()
        return len(sessions)

    def export_sessions(self, output_path: str) -> None:
        """Export all sessions to a file.

        Args:
            output_path: Path to export to.
        """
        sessions = self.load_all_sessions()
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(sessions, f, indent=2, ensure_ascii=False)

    def import_sessions(self, input_path: str) -> int:
        """Import sessions from a file.

        Args:
            input_path: Path to import from.

        Returns:
            Number of sessions imported.
        """
        with open(input_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return 0

        existing = self.load_all_sessions()
        existing.update(data)
        self.ensure_storage_dir()
        self._write_sessions(existing)
        return len(data)