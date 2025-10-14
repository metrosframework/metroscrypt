import os
import json

class Config:
    """Simple configuration manager class"""
    def __init__(self, file_path="config/vstudio.json"):
        self.file_path = file_path
        self.settings = {}
        self.load()
        
    def load(self):
        """Load settings from file"""
        if os.path.exists(self.file_path):
            try:
                with open(self.file_path, 'r') as f:
                    self.settings = json.load(f)
            except Exception as e:
                print(f"Error loading settings: {e}")
                self.settings = {}
        else:
            self.settings = {}
            
    def save(self):
        """Save settings to file"""
        try:
            os.makedirs(os.path.dirname(self.file_path), exist_ok=True)
            with open(self.file_path, 'w') as f:
                json.dump(self.settings, f, indent=4)
        except Exception as e:
            print(f"Error saving settings: {e}")
            
    def get(self, section, key, fallback=None):
        """Get a value from settings with fallback"""
        if section in self.settings and key in self.settings[section]:
            return self.settings[section][key]
        return fallback
        
    def set(self, section, key, value):
        """Set a value in settings"""
        if section not in self.settings:
            self.settings[section] = {}
        self.settings[section][key] = value
        self.save() 