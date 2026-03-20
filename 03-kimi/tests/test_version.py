"""Tests for version utilities."""

import unittest
from plugman.utils.version import Version, VersionConstraint


class TestVersion(unittest.TestCase):
    """Test cases for Version class."""
    
    def test_parse_simple(self):
        """Test parsing simple version strings."""
        v = Version.parse("1.2.3")
        self.assertEqual(v.major, 1)
        self.assertEqual(v.minor, 2)
        self.assertEqual(v.patch, 3)
    
    def test_parse_partial(self):
        """Test parsing partial version strings."""
        v = Version.parse("1")
        self.assertEqual(v.major, 1)
        self.assertEqual(v.minor, 0)
        self.assertEqual(v.patch, 0)
        
        v = Version.parse("1.2")
        self.assertEqual(v.major, 1)
        self.assertEqual(v.minor, 2)
        self.assertEqual(v.patch, 0)
    
    def test_parse_with_prerelease(self):
        """Test parsing version with prerelease."""
        v = Version.parse("1.0.0-alpha")
        self.assertEqual(v.major, 1)
        self.assertEqual(v.prerelease, "alpha")
    
    def test_parse_with_build(self):
        """Test parsing version with build metadata."""
        v = Version.parse("1.0.0+build.123")
        self.assertEqual(v.major, 1)
        self.assertEqual(v.build, "build.123")
    
    def test_parse_invalid(self):
        """Test parsing invalid version strings."""
        with self.assertRaises(ValueError):
            Version.parse("invalid")
        with self.assertRaises(ValueError):
            Version.parse("")
    
    def test_comparison(self):
        """Test version comparison."""
        self.assertTrue(Version.parse("1.0.0") < Version.parse("2.0.0"))
        self.assertTrue(Version.parse("1.0.0") < Version.parse("1.1.0"))
        self.assertTrue(Version.parse("1.0.0") < Version.parse("1.0.1"))
        self.assertTrue(Version.parse("1.0.0") == Version.parse("1.0.0"))
        self.assertTrue(Version.parse("1.0.0") >= Version.parse("1.0.0"))
    
    def test_str(self):
        """Test version string representation."""
        self.assertEqual(str(Version.parse("1.2.3")), "1.2.3")
        self.assertEqual(str(Version.parse("1.0.0-alpha")), "1.0.0-alpha")
        self.assertEqual(str(Version.parse("1.0.0+build")), "1.0.0+build")


class TestVersionConstraint(unittest.TestCase):
    """Test cases for VersionConstraint class."""
    
    def test_wildcard(self):
        """Test wildcard constraint."""
        c = VersionConstraint("*")
        self.assertTrue(c.matches(Version.parse("1.0.0")))
        self.assertTrue(c.matches(Version.parse("2.5.10")))
    
    def test_exact(self):
        """Test exact version constraint."""
        c = VersionConstraint("1.2.3")
        self.assertTrue(c.matches(Version.parse("1.2.3")))
        self.assertFalse(c.matches(Version.parse("1.2.4")))
    
    def test_greater_than(self):
        """Test greater than constraint."""
        c = VersionConstraint(">1.0.0")
        self.assertTrue(c.matches(Version.parse("1.0.1")))
        self.assertTrue(c.matches(Version.parse("2.0.0")))
        self.assertFalse(c.matches(Version.parse("1.0.0")))
        self.assertFalse(c.matches(Version.parse("0.9.9")))
    
    def test_less_than(self):
        """Test less than constraint."""
        c = VersionConstraint("<2.0.0")
        self.assertTrue(c.matches(Version.parse("1.9.9")))
        self.assertTrue(c.matches(Version.parse("1.0.0")))
        self.assertFalse(c.matches(Version.parse("2.0.0")))
        self.assertFalse(c.matches(Version.parse("2.0.1")))
    
    def test_greater_equal(self):
        """Test greater than or equal constraint."""
        c = VersionConstraint(">=1.0.0")
        self.assertTrue(c.matches(Version.parse("1.0.0")))
        self.assertTrue(c.matches(Version.parse("1.0.1")))
        self.assertFalse(c.matches(Version.parse("0.9.9")))
    
    def test_less_equal(self):
        """Test less than or equal constraint."""
        c = VersionConstraint("<=1.0.0")
        self.assertTrue(c.matches(Version.parse("1.0.0")))
        self.assertTrue(c.matches(Version.parse("0.9.9")))
        self.assertFalse(c.matches(Version.parse("1.0.1")))
    
    def test_caret(self):
        """Test caret constraint (compatible version)."""
        c = VersionConstraint("^1.2.3")
        self.assertTrue(c.matches(Version.parse("1.2.3")))
        self.assertTrue(c.matches(Version.parse("1.3.0")))
        self.assertTrue(c.matches(Version.parse("1.9.9")))
        self.assertFalse(c.matches(Version.parse("2.0.0")))
        self.assertFalse(c.matches(Version.parse("1.2.2")))
    
    def test_tilde(self):
        """Test tilde constraint (approximately equivalent)."""
        c = VersionConstraint("~1.2.3")
        self.assertTrue(c.matches(Version.parse("1.2.3")))
        self.assertTrue(c.matches(Version.parse("1.2.9")))
        self.assertFalse(c.matches(Version.parse("1.3.0")))
        self.assertFalse(c.matches(Version.parse("1.2.2")))
    
    def test_multiple(self):
        """Test multiple constraints."""
        c = VersionConstraint(">=1.0.0,<2.0.0")
        self.assertTrue(c.matches(Version.parse("1.0.0")))
        self.assertTrue(c.matches(Version.parse("1.5.0")))
        self.assertFalse(c.matches(Version.parse("2.0.0")))
        self.assertFalse(c.matches(Version.parse("0.9.9")))


if __name__ == "__main__":
    unittest.main()
