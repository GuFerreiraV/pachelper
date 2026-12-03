from __future__ import annotations

import os
import tempfile
import unittest

from pachelper import pacman
from pachelper.pacman import Risk, ValidationError


class InstallTests(unittest.TestCase):
    def test_install_simple(self):
        command = pacman.install("git")
        self.assertEqual(command.argv, ("pacman", "-S", "--noconfirm", "git"))
        self.assertTrue(command.needs_root)
        self.assertEqual(command.risk, Risk.CAREFUL)

    def test_install_multiple_with_needed_and_update(self):
        command = pacman.install("git neovim", needed=True, update_first=True)
        self.assertEqual(
            command.argv,
            ("pacman", "-Syu", "--needed", "--noconfirm", "git", "neovim"),
        )

    def test_install_rejects_empty(self):
        with self.assertRaises(ValidationError):
            pacman.install("   ")

    def test_install_rejects_invalid_name(self):
        with self.assertRaises(ValidationError):
            pacman.install("git; rm -rf /")

    def test_install_accepts_repo_prefix(self):
        command = pacman.install("extra/firefox")
        self.assertIn("extra/firefox", command.argv)

    def test_update_system(self):
        self.assertEqual(
            pacman.update_system().argv, ("pacman", "-Syu", "--noconfirm")
        )
        self.assertEqual(
            pacman.update_system(refresh_db=True).argv,
            ("pacman", "-Syyu", "--noconfirm"),
        )


class SearchTests(unittest.TestCase):
    def test_search(self):
        command = pacman.search("docker")
        self.assertEqual(command.argv, ("pacman", "-Ss", "docker"))
        self.assertFalse(command.needs_root)
        self.assertEqual(command.risk, Risk.SAFE)

    def test_search_rejects_empty(self):
        with self.assertRaises(ValidationError):
            pacman.search("  ")

    def test_search_rejects_leading_dash(self):
        with self.assertRaises(ValidationError):
            pacman.search("-Syu")


class RemoveTests(unittest.TestCase):
    def test_remove_default_mode(self):
        command = pacman.remove("firefox")
        self.assertEqual(
            command.argv, ("pacman", "-Rns", "--noconfirm", "firefox")
        )

    def test_remove_rdd_is_destructive(self):
        command = pacman.remove("firefox", mode="Rdd")
        self.assertEqual(command.risk, Risk.DESTRUCTIVE)

    def test_remove_invalid_mode(self):
        with self.assertRaises(ValidationError):
            pacman.remove("firefox", mode="Rz")

    def test_orphan_removal(self):
        command = pacman.orphan_removal(["a", "b"])
        self.assertEqual(
            command.argv, ("pacman", "-Rns", "--noconfirm", "a", "b")
        )

    def test_orphan_removal_empty(self):
        with self.assertRaises(ValidationError):
            pacman.orphan_removal([])


class CleanTests(unittest.TestCase):
    def test_clean_cache(self):
        self.assertEqual(
            pacman.clean_cache().argv, ("pacman", "-Sc", "--noconfirm")
        )

    def test_clean_cache_all_is_destructive(self):
        command = pacman.clean_cache(all_versions=True)
        self.assertEqual(command.argv, ("pacman", "-Scc", "--noconfirm"))
        self.assertEqual(command.risk, Risk.DESTRUCTIVE)

    def test_paccache(self):
        self.assertEqual(pacman.paccache(2).argv, ("paccache", "-rk2"))

    def test_paccache_bounds(self):
        with self.assertRaises(ValidationError):
            pacman.paccache(0)
        with self.assertRaises(ValidationError):
            pacman.paccache(21)


class LocalFileTests(unittest.TestCase):
    def test_install_local_resolves_absolute_path(self):
        with tempfile.NamedTemporaryFile(suffix=".pkg.tar.zst") as handle:
            command = pacman.install_local(handle.name)
            self.assertEqual(command.argv[1], "-U")
            self.assertTrue(os.path.isabs(command.argv[-1]))

    def test_install_local_missing(self):
        with self.assertRaises(ValidationError):
            pacman.install_local("/caminho/que/nao/existe.pkg.tar.zst")

    def test_install_local_rejects_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValidationError):
                pacman.install_local(directory)


class ProviderAndReasonTests(unittest.TestCase):
    def test_file_db_update(self):
        self.assertEqual(pacman.file_db_update().argv, ("pacman", "-Fy"))

    def test_file_search(self):
        self.assertEqual(pacman.file_search("ifconfig").argv, ("pacman", "-F", "ifconfig"))

    def test_set_reason(self):
        self.assertEqual(
            pacman.set_reason("python", as_dependency=True).argv,
            ("pacman", "-D", "--asdeps", "--noconfirm", "python"),
        )
        self.assertEqual(
            pacman.set_reason("python", as_dependency=False).argv,
            ("pacman", "-D", "--asexplicit", "--noconfirm", "python"),
        )


class QueryTests(unittest.TestCase):
    def test_all(self):
        self.assertEqual(pacman.query("all").argv, ("pacman", "-Q"))

    def test_required_argument(self):
        with self.assertRaises(ValidationError):
            pacman.query("files")

    def test_package_argument(self):
        self.assertEqual(
            pacman.query("files", "bash").argv, ("pacman", "-Ql", "bash")
        )

    def test_owner_requires_existing_path(self):
        with self.assertRaises(ValidationError):
            pacman.query("owner", "/nao/existe")

    def test_unknown(self):
        with self.assertRaises(ValidationError):
            pacman.query("nope")

    def test_optional_argument(self):
        self.assertEqual(pacman.query("info").argv, ("pacman", "-Qi"))


class ParseSearchTests(unittest.TestCase):
    OUTPUT = """\
extra/docker 1:28.5.1-1
    Pack, ship and run any application as a lightweight container
core/docker 1:28.5.1-1 [installed]
    Docker container runtime
    com uma segunda linha
"""

    def test_parses_results(self):
        results = pacman.parse_search(self.OUTPUT)
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0].repo, "extra")
        self.assertEqual(results[0].name, "docker")
        self.assertEqual(results[0].version, "1:28.5.1-1")
        self.assertIn("lightweight container", results[0].description)
        self.assertFalse(results[0].installed)

    def test_marks_installed_and_joins_description(self):
        results = pacman.parse_search(self.OUTPUT)
        self.assertTrue(results[1].installed)
        self.assertEqual(
            results[1].description, "Docker container runtime com uma segunda linha"
        )

    def test_ignores_garbage(self):
        self.assertEqual(pacman.parse_search("linha solta\n"), [])


class MiscTests(unittest.TestCase):
    def test_parse_orphans(self):
        self.assertEqual(
            pacman.parse_orphans("pacote-a\n\npacote-b\n"), ["pacote-a", "pacote-b"]
        )

    def test_hint_for_lock(self):
        hint = pacman.hint_for("error: unable to lock database")
        self.assertIn("travado", hint)

    def test_hint_for_unknown(self):
        self.assertIsNone(pacman.hint_for("tudo certo"))

    def test_display_quotes_arguments(self):
        command = pacman.Command(("pacman", "-S", "a b"))
        self.assertEqual(command.display(), "pacman -S 'a b'")

    def test_display_with_root(self):
        command = pacman.Command(("pacman", "-Syu"), needs_root=True)
        self.assertEqual(command.display(), "sudo pacman -Syu")


if __name__ == "__main__":
    unittest.main()
