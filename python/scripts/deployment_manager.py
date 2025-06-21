from pathlib import Path
import os
import shutil
import logging
from datetime import datetime
from typing import Union, List, Dict, Optional
import json
import time

class DeploymentManager:
    """
    DeploymentManager handles deployment operations for models and expert advisors (EA),
    manages logs, and maintains deployment status for the AI-Forex-Trader project.
    """

    def __init__(self, project_root: Union[str, Path] = None):
        """
        Initialize the deployment manager, configure logging, and ensure necessary directories exist.

        Args:
            project_root (Union[str, Path], optional): Root path for the project. Defaults to environment variable
                'AI_FX_TRADER_ROOT' or 'C:/AI-Forex-Trader'.
        """
        self.logger = logging.getLogger('deployment_manager')
        self.logger.setLevel(logging.INFO)

        if project_root is None:
            project_root = os.getenv('AI_FX_TRADER_ROOT', 'C:/AI-Forex-Trader')

        self.project_root = Path(project_root)
        self.model_dir = self.project_root / "model"
        self.mt5_path = Path(os.getenv('APPDATA', '')) / "MetaQuotes/Terminal/D0E8209F77C8CF37AD8BF550E51FF075/MQL5/Experts"
        self.unknown_dir = self.project_root / "resources/unknown"
        self.deploy_log_path = self.project_root / "deploy_log.txt"
        self.status_path = self.project_root / "deploy_status.json"

        for path in [self.model_dir, self.unknown_dir]:
            path.mkdir(parents=True, exist_ok=True)

        self._configure_logger(self.deploy_log_path)
        self.deployment_status = self._load_status()

    def _configure_logger(self, log_path: Path):
        """Configure logger with file handler if not already set."""
        if not self.logger.hasHandlers():
            fh = logging.FileHandler(log_path)
            formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
            fh.setFormatter(formatter)
            self.logger.addHandler(fh)

    def _load_status(self) -> Dict:
        """Load deployment status from JSON file."""
        if self.status_path.exists():
            try:
                with open(self.status_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except json.JSONDecodeError:
                self.logger.error("Failed to parse deployment status file")
        return {}

    def _save_status(self, status: Dict) -> None:
        """Atomically save deployment status to JSON file."""
        try:
            temp_path = self.status_path.with_suffix('.tmp')
            with open(temp_path, 'w', encoding='utf-8') as f:
                json.dump(status, f, indent=2)
            temp_path.replace(self.status_path)
        except Exception as e:
            self.logger.error(f"Failed to save deployment status: {e}")

    def _log_deployment(self, deploy_type: str, filename: str, target_path: Union[str, Path],
                        status: bool = True, error: Optional[str] = None) -> None:
        """
        Log deployment event to status JSON and log file.

        Args:
            deploy_type (str): Type of deployment ('model', 'ea', etc.)
            filename (str): Name of the deployed file.
            target_path (Union[str, Path]): Path where the file was deployed.
            status (bool): Whether the deployment was successful.
            error (Optional[str]): Error message if failed.
        """
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%SZ")
        self.deployment_status[timestamp] = {
            "type": deploy_type,
            "file": filename,
            "target": str(target_path),
            "status": "success" if status else "failed",
            "error": error
        }
        self._save_status(self.deployment_status)
        log_line = f"{timestamp} - {deploy_type.capitalize()}: {filename} -> {target_path}"
        if not status:
            log_line += f" [FAILED: {error}]"
            self.logger.error(log_line)
        else:
            self.logger.info(log_line)
        try:
            with open(self.deploy_log_path, 'a', encoding='utf-8') as f:
                f.write(log_line + "\n")
        except Exception as e:
            self.logger.error(f"Failed to write deployment log: {e}")

    def deploy_model(self, model_path: Union[str, Path], retries: int = 3) -> bool:
        """
        Deploy a model file to the model directory.

        Args:
            model_path (Union[str, Path]): Path to the model file.
            retries (int): Number of retry attempts for file copy if locked.

        Returns:
            bool: True if deployment succeeded, False otherwise.
        """
        try:
            model_path = Path(model_path)
            if not model_path.is_file():
                error_msg = f"Model file not found or not a file: {model_path}"
                self.logger.error(error_msg)
                self._log_deployment("model", model_path.name, self.model_dir, False, error_msg)
                return False

            dest_path = self.model_dir / model_path.name
            for attempt in range(retries):
                try:
                    shutil.copy2(model_path, dest_path)
                    size_mb = dest_path.stat().st_size / (1024 * 1024)
                    self._log_deployment("model", model_path.name, dest_path, True)
                    self.deployment_status[str(datetime.now())] = {
                        "type": "model",
                        "file": model_path.name,
                        "status": "success",
                        "size_mb": f"{size_mb:.2f}"
                    }
                    self._save_status(self.deployment_status)
                    self.logger.info(f"Model {model_path.name} deployed to {dest_path}")
                    return True
                except PermissionError:
                    if attempt == retries - 1:
                        error_msg = f"Model file is locked after {retries} attempts"
                        self.logger.error(f"{error_msg}: {dest_path}")
                        self._log_deployment("model", model_path.name, dest_path, False, error_msg)
                        return False
                    time.sleep(1)
            return False
        except Exception as e:
            error_msg = f"Model deployment failed: {str(e)}"
            self.logger.error(error_msg)
            self._log_deployment("model", str(model_path), self.model_dir, False, error_msg)
            return False

    def deploy_ea(self, ea_path: Union[str, Path]) -> bool:
        """
        Deploy an expert advisor (EA) file to the MT5 path.

        Args:
            ea_path (Union[str, Path]): Path to the EA file.

        Returns:
            bool: True if deployment succeeded, False otherwise.
        """
        try:
            ea_path = Path(ea_path)
            if not ea_path.is_file():
                self.logger.error(f"EA file not found or not a file: {ea_path}")
                self._log_deployment("ea", ea_path.name, self.mt5_path, False, "EA file not found or not a file")
                return False

            if not self.mt5_path.exists():
                self.mt5_path.mkdir(parents=True, exist_ok=True)

            dest_path = self.mt5_path / ea_path.name
            shutil.copy2(ea_path, dest_path)
            self._log_deployment("ea", ea_path.name, dest_path)
            return True
        except Exception as e:
            self.logger.error(f"EA deployment failed: {e}")
            self._log_deployment("ea", str(ea_path), self.mt5_path, False, str(e))
            return False

    def move_to_unknown(self, file_path: Union[str, Path]) -> bool:
        """
        Move a file to the 'unknown' directory.

        Args:
            file_path (Union[str, Path]): Path to the file.

        Returns:
            bool: True if move succeeded, False otherwise.
        """
        try:
            file_path = Path(file_path)
            if not file_path.is_file():
                self.logger.error(f"File not found or not a file: {file_path}")
                return False

            self.unknown_dir.mkdir(parents=True, exist_ok=True)
            dest_path = self.unknown_dir / file_path.name
            if dest_path.exists():
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                dest_path = self.unknown_dir / f"{file_path.stem}_{timestamp}{file_path.suffix}"

            shutil.move(str(file_path), str(dest_path))
            self._log_deployment("moved", file_path.name, "unknown")
            return True
        except Exception as e:
            self.logger.error(f"Move to unknown failed: {e}")
            return False

    def get_deployment_history(self) -> List[Dict[str, str]]:
        """
        Retrieve deployment history from the log file.

        Returns:
            List[Dict[str, str]]: List of deployment log entries.
        """
        history: List[Dict[str, str]] = []
        try:
            for encoding in ['utf-8', 'utf-16']:
                try:
                    with open(self.deploy_log_path, 'r', encoding=encoding) as f:
                        for line in f:
                            if line.strip():
                                try:
                                    timestamp, action = line.split(" - ", 1)
                                    history.append({
                                        "timestamp": timestamp.strip(),
                                        "action": action.strip()
                                    })
                                except ValueError:
                                    continue
                    break
                except UnicodeError:
                    continue
        except Exception as e:
            self.logger.error(f"Failed to read deployment history: {str(e)}")
        return history

    def cleanup_old_models(self, keep_latest: int = 5) -> None:
        """
        Remove old model files, keeping only the latest 'keep_latest' models.

        Args:
            keep_latest (int): Number of latest models to keep.
        """
        try:
            models = sorted(self.model_dir.glob("*.pkl"), key=lambda f: f.stat().st_mtime, reverse=True)
            for model in models[keep_latest:]:
                try:
                    model.unlink()
                    self.logger.info(f"Removed old model: {model.name}")
                except Exception as e:
                    self.logger.error(f"Failed to remove model {model.name}: {str(e)}")
        except Exception as e:
            self.logger.error(f"Cleanup failed: {str(e)}")

    def verify_deployment(self) -> Dict[str, Union[bool, Optional[dict]]]:
        """
        Verify the deployment environment and assets.

        Returns:
            Dict[str, Union[bool, Optional[dict]]]: Status of deployment checks.
        """
        return {
            "models_present": any(self.model_dir.glob("*.pkl")),
            "ea_present": any(self.mt5_path.glob("*.ex5")),
            "logs_accessible": self.deploy_log_path.exists(),
            "directories_ready": all(p.exists() for p in [self.model_dir, self.mt5_path, self.unknown_dir]),
            "model_readable": all(os.access(f, os.R_OK) for f in self.model_dir.glob("*.pkl")),
            "ea_readable": all(os.access(f, os.R_OK) for f in self.mt5_path.glob("*.ex5")),
            "deployment_status": bool(self.deployment_status),
            "last_deployment": (
                self.deployment_status.get(list(self.deployment_status.keys())[-1], {})
                if self.deployment_status else None
            )
        }

    def clear_terminal(self):
        """Clear the terminal and print deployment status summary."""
        os.system('cls' if os.name == 'nt' else 'clear')
        print("[+] Checking deployment status...")
        print(f"[✓] Model directory: {self.model_dir}")
        print(f"[✓] MT5 path: {self.mt5_path}")
        history = self.get_deployment_history()
        print(f"[✓] Total deployments: {len(history)}")
