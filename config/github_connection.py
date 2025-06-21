||| c:/AI-Forex-Trader/python/utils/github_connection.py |||
import os
import json
import requests
from datetime import datetime
from typing import Optional, Dict, Any, List
import logging
class GitHubConnection:
    def __init__(self, config_path: str = "config/github_config.json"):
        """Initialize GitHub connection with configuration."""
        self.config_path = config_path
        self.config = self._load_config()
        self.session = requests.Session()
        self._setup_session()
        self.logger = self._setup_logger()
    def _load_config(self) -> Dict[str, Any]:
        """Load GitHub configuration from JSON file."""
        try:
            with open(self.config_path, 'r') as f:
                return json.load(f)
        except Exception as e:
            raise RuntimeError(f"Failed to load GitHub config: {e}")
    def _setup_session(self) -> None:
        """Configure requests session with authentication and headers."""
        self.session.headers.update({
            'Authorization': f'token {self.config["github"]["api_token"]}',
            **self.config["github"]["headers"]
        })
    def _setup_logger(self) -> logging.Logger:
        """Setup logging for GitHub operations."""
        logger = logging.getLogger('github_connection')
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            handler = logging.FileHandler('logs/github_sync.log')
            formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        
        return logger
    def _make_request(self, method: str, endpoint: str, **kwargs) -> Optional[Dict]:
        """Make authenticated request to GitHub API."""
        url = f"{self.config['github']['api_base_url']}/{endpoint.lstrip('/')}"
        
        try:
            response = self.session.request(
                method=method,
                url=url,
                timeout=self.config['github']['timeout'],
                **kwargs
            )
            response.raise_for_status()
            return response.json() if response.content else None
        except Exception as e:
            self.logger.error(f"GitHub API request failed: {e}")
            raise
    def get_repository_info(self) -> Dict[str, Any]:
        """Get information about the configured repository."""
        endpoint = f"repos/{self.config['github']['owner']}/{self.config['github']['repository']}"
        return self._make_request('GET', endpoint)
    def create_commit(self, files: List[Dict[str, str]], message: str) -> Optional[str]:
        """Create a commit with specified files."""
        try:
            # Get the latest commit SHA
            branch_info = self._make_request(
                'GET',
                f"repos/{self.config['github']['owner']}/{self.config['github']['repository']}/branches/{self.config['github']['branch']}"
            )
            base_sha = branch_info['commit']['sha']
            # Create blob for each file
            blobs = []
            for file in files:
                with open(file['path'], 'rb') as f:
                    content = f.read()
                    blob = self._make_request(
                        'POST',
                        f"repos/{self.config['github']['owner']}/{self.config['github']['repository']}/git/blobs",
                        json={'content': content.decode('utf-8'), 'encoding': 'utf-8'}
                    )
                    blobs.append({'path': file['path'], 'sha': blob['sha'], 'mode': '100644', 'type': 'blob'})
            # Create tree
            tree = self._make_request(
                'POST',
                f"repos/{self.config['github']['owner']}/{self.config['github']['repository']}/git/trees",
                json={'base_tree': base_sha, 'tree': blobs}
            )
            # Create commit
            commit = self._make_request(
                'POST',
                f"repos/{self.config['github']['owner']}/{self.config['github']['repository']}/git/commits",
                json={
                    'message': message,
                    'tree': tree['sha'],
                    'parents': [base_sha]
                }
            )
            # Update reference
            self._make_request(
                'PATCH',
                f"repos/{self.config['github']['owner']}/{self.config['github']['repository']}/git/refs/heads/{self.config['github']['branch']}",
                json={'sha': commit['sha']}
            )
            return commit['sha']
        except Exception as e:
            self.logger.error(f"Failed to create commit: {e}")
            return None
    def sync_files(self) -> bool:
        """Sync files based on configured patterns."""
        if not self.config['sync']['auto_push']:
            return False
        try:
            files_to_sync = []
            for pattern in self.config['sync']['file_patterns']:
                # Implementation for file pattern matching and sync
                pass
            if files_to_sync:
                message = f"Auto-sync: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
                self.create_commit(files_to_sync, message)
                return True
            return False
        except Exception as e:
            self.logger.error(f"File sync failed: {e}")
            return False
    def __enter__(self):
        """Context manager entry."""
        return self
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.session.close()