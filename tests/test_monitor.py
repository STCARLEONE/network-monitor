import unittest
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from main import NetworkMonitorTab


class TestNetworkMonitor(unittest.TestCase):
    def test_initial_values(self):
        tab = NetworkMonitorTab()
        self.assertEqual(tab.host, "8.8.8.8")
        self.assertEqual(tab.interval, 250)
        self.assertEqual(tab.warning_threshold, 100)
        self.assertFalse(tab.running)

    def test_stat_labels_exist(self):
        tab = NetworkMonitorTab()
        self.assertIn("ping", tab.stat_labels)
        self.assertIn("jitter", tab.stat_labels)
        self.assertIn("loss", tab.stat_labels)


if __name__ == '__main__':
    unittest.main()
