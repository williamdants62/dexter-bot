from pathlib import Path
import json
import os
import tempfile
import threading
from typing import Any, Dict, Optional, Union

DEFAULT_GUILD_KEY = "global"
DEFAULT_GUILD_TEMPLATE = {
    "dexter_persona": None,
    "auto_role": None,
    "admin_channel": None,
    "notification_channel": None
}


class ConfigManager:
    def __init__(self, project_root: Union[str, Path], filename: str = "config.json"):
        self.project_root = Path(project_root)
        self.config_path = self.project_root / filename
        self._lock = threading.RLock()
        self._data: Dict[str, Any] = {}
        self._initialized = False

    def init(self) -> None:
        with self._lock:
            print(f"📂 [ConfigManager] Initializing with config path: {self.config_path}")
            print(f"📂 [ConfigManager] Config exists: {self.config_path.exists()}")
            self._load()
            print(f"📂 [ConfigManager] After _load, data: {self._data}")
            self._migrate_if_needed()
            print(f"📂 [ConfigManager] After migration, data: {self._data}")
            self._normalize_all()
            print(f"📂 [ConfigManager] After normalization, data: {self._data}")
            self._initialized = True

    def _load(self) -> None:
        if not self.config_path.exists():
            self._data = {}
            return

        try:
            with self.config_path.open("r", encoding="utf-8") as f:
                self._data = json.load(f) or {}
        except json.JSONDecodeError:
            bad_path = self.config_path.with_suffix(".bad.json")
            try:
                os.replace(self.config_path, bad_path)
                print(f"📂 [ConfigManager] Invalid config.json. Renaming to {bad_path}. Creating empty configuration file.")
            except Exception as e:
                print(f"📂 [ConfigManager] Error renaming invalid configurationfile: {e}")
            self._data = {}

    def _migrate_if_needed(self) -> None:
        if not self._data:
            return

        all_values_dicts = all(isinstance(v, dict) for v in self._data.values())
        if all_values_dicts:
            return

        print("📂 [ConfigManager] Detectado formato antigo de config. Migrando para formato por-guild...")
        old = self._data.copy()
        self._data = {DEFAULT_GUILD_KEY: {}}
        for k, v in old.items():
            self._data[DEFAULT_GUILD_KEY][k] = v

        self.save()
        print("📂 [ConfigManager] Migração concluída. Campos migrados para a chave 'global'.")

    def _normalize_all(self) -> None:
        if not self._data:
            self._data[DEFAULT_GUILD_KEY] = DEFAULT_GUILD_TEMPLATE.copy()

        for key, entry in list(self._data.items()):
            if not isinstance(entry, dict):
                self._data[key] = {}
                entry = self._data[key]
            for t_k, t_v in DEFAULT_GUILD_TEMPLATE.items():
                entry.setdefault(t_k, t_v)
            for ch_key in ("admin_channel", "notification_channel"):
                entry[ch_key] = self._normalize_channel_value(entry.get(ch_key))
            persona = entry.get("dexter_persona")
            if isinstance(persona, str):
                persona = persona.lower() if persona.strip() else None
            entry["dexter_persona"] = persona

    @staticmethod
    def _normalize_channel_value(value: Any) -> Optional[int]:
        if value is None:
            return None
        if isinstance(value, int):
            return value
        if isinstance(value, str):
            v = value.strip().lower()
            if v in ("none", ""):
                return None
            if v.isdigit():
                return int(v)
        return None

    @staticmethod
    def _guild_key(guild_id: Optional[Union[int, str]]) -> str:
        if guild_id is None:
            return DEFAULT_GUILD_KEY
        return str(guild_id)

    def ensure_guild_entry(self, guild_id: Optional[Union[int, str]]) -> bool:
        key = self._guild_key(guild_id)
        print(f"🔒 Checking {guild_id} on config.json...")
        with self._lock:
            if key not in self._data:
                print(f"🔒 {guild_id} not in config.json. Creating...")
                self._data[key] = {
                    k: (None if v is None else v) for k, v in DEFAULT_GUILD_TEMPLATE.items()
                }
                self.save()
                print(f"🔒 Entry created for guild {guild_id}")
                return True
            else:
                print(f"🔒 {guild_id} already exists in config")
                return False

    def get_guild_config(self, guild_id: Optional[Union[int, str]]) -> Dict[str, Any]:
        key = self._guild_key(guild_id)
        with self._lock:
            if key not in self._data:
                self._data[key] = {k: None for k in DEFAULT_GUILD_TEMPLATE.keys()}
            return self._data[key]

    def set_guild_value(self, guild_id: Optional[Union[int, str]], key: str, value: Any, save: bool = True) -> None:
        gkey = self._guild_key(guild_id)
        with self._lock:
            if gkey not in self._data:
                self._data[gkey] = {k: None for k in DEFAULT_GUILD_TEMPLATE.keys()}

            if key in ("admin_channel", "notification_channel"):
                norm = self._normalize_channel_value(value)
                self._data[gkey][key] = norm
            elif key == "dexter_persona":
                self._data[gkey][key] = (value.lower() if isinstance(value, str) and value.strip() else None)
            else:
                self._data[gkey][key] = value

            if save:
                self.save()

    def save(self) -> None:
        with self._lock:
            tmp_dir = self.config_path.parent
            try:
                print(f"💾 [ConfigManager] Saving config to {self.config_path}")
                print(f"💾 [ConfigManager] Data to save: {self._data}")

                with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=tmp_dir, delete=False) as tf:
                    json.dump(self._data, tf, ensure_ascii=False, indent=2)
                    temp_name = tf.name
                    print(f"💾 [ConfigManager] Temporary file created: {temp_name}")

                os.replace(temp_name, self.config_path)
                print(f"💾 [ConfigManager] Config saved successfully!")

            except Exception as e:
                print(f"💾 [ConfigManager] Error saving config: {e}")
                try:
                    if 'temp_name' in locals() and os.path.exists(temp_name):
                        os.remove(temp_name)
                        print(f"💾 [ConfigManager] Temporary file {temp_name} removed")
                except Exception as e2:
                    print(f"💾 [ConfigManager] Also error removing temp file: {e2}")

    def get_channel_id(self, guild_id: Optional[Union[int, str]], key: str) -> Optional[int]:
        if key not in ("admin_channel", "notification_channel"):
            raise ValueError("key must be 'admin_channel' or 'notification_channel'")
        with self._lock:
            cfg = self.get_guild_config(guild_id)
            return cfg.get(key)

    def set_channel_id(self, guild_id: Optional[Union[int, str]], key: str, channel_id: Optional[Union[int, str]]) -> None:
        self.set_guild_value(guild_id, key, channel_id, save=True)
