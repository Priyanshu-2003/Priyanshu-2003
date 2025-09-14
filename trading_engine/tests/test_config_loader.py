import unittest
from pathlib import Path
import yaml
import os
import sys

# Add the project root to the Python path to allow imports from the engine
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

from utils.config_loader import load_config

class TestConfigLoader(unittest.TestCase):
    """
    Unit tests for the configuration loader utility.
    """

    def setUp(self):
        """Set up a temporary config file for testing purposes."""
        self.test_dir = Path(__file__).resolve().parent
        self.config_path = self.test_dir / 'test_config.yaml'
        self.test_data = {
            'kite': {
                'api_key': 'test_key',
                'api_secret': 'test_secret'
            },
            'redis': {
                'host': 'localhost',
                'port': 6379
            }
        }
        # Create the temporary YAML file
        with open(self.config_path, 'w') as f:
            yaml.dump(self.test_data, f)

    def tearDown(self):
        """Clean up by removing the temporary config file."""
        if os.path.exists(self.config_path):
            os.remove(self.config_path)

    def test_load_config_success(self):
        """
        Tests that the configuration is loaded correctly and matches the test data.
        """
        loaded_config = load_config(self.config_path)
        self.assertEqual(loaded_config, self.test_data)

    def test_load_config_file_not_found(self):
        """
        Tests that a FileNotFoundError is raised when trying to load a non-existent file.
        """
        with self.assertRaises(FileNotFoundError):
            load_config('a_file_that_does_not_exist.yaml')

if __name__ == '__main__':
    unittest.main()
