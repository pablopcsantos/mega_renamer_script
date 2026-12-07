"""Testes locais sem conectar ao MEGA (biblioteca padrão unittest)."""
import argparse
import subprocess
import sys
import unittest
from unittest.mock import patch

import mega_renamer as m


def opts(**overrides):
    defaults = dict(
        add_prefix=None, remove_prefix=None, add_suffix=None, remove_suffix=None,
        remove_segment=None, replace=None, delete_chars=None, regex=False,
        ignore_case=False, exclude_prefix=None, exclude_suffix=None,
        filter=None, ext=None, longer_than=None, shorter_than=None,
        recursive=False, include_folders=False, on_conflict="skip",
    )
    defaults.update(overrides)
    return argparse.Namespace(**defaults)


def changes(plan):
    return {old: new for _, old, new, _ in plan if new is not None}


def skips(plan):
    return {old: notes for _, old, new, notes in plan if new is None}


class ExclusionTests(unittest.TestCase):
    def setUp(self):
        m.SNAPSHOT.clear()

    def collect_from(self, names, args):
        with patch.object(m, "list_dir", return_value=[(name, False) for name in names]):
            return m.collect("/Fotos", args)

    def test_multiple_excluded_prefixes_avoid_duplicates(self):
        args = opts(add_prefix="novo_", exclude_prefix=["IMG_", "antigo_"])
        plan = self.collect_from(["foto.jpg", "IMG_foto.jpg", "antigo_foto.jpg", "novo_foto.jpg"], args)
        self.assertEqual(changes(plan), {})
        # O destino "novo_foto.jpg" já existe, portanto é conflito e não sobrescreve.
        self.assertIn("foto.jpg", skips(plan))
        self.assertIn("prefixo excluído", skips(plan)["IMG_foto.jpg"][0])
        self.assertIn("prefixo excluído", skips(plan)["antigo_foto.jpg"][0])
        self.assertIn("novo_foto.jpg", skips(plan))

    def test_multiple_excluded_prefixes_without_collision(self):
        args = opts(add_prefix="novo_", exclude_prefix=["IMG_", "antigo_"])
        plan = self.collect_from(["praia.jpg", "IMG_foto.jpg", "antigo_foto.jpg"], args)
        self.assertEqual(changes(plan), {"praia.jpg": "novo_praia.jpg"})
        self.assertEqual(len(skips(plan)), 2)

    def test_multiple_suffixes_before_extension(self):
        args = opts(add_suffix="_2026", exclude_suffix=["_2025", "_final"])
        plan = self.collect_from(["foto.jpg", "foto_2025.jpg", "clipe_final.mp4", "foto.jpg.bak"], args)
        self.assertEqual(changes(plan), {
            "foto.jpg": "foto_2026.jpg",
            "foto.jpg.bak": "foto.jpg_2026.bak",
        })
        self.assertIn("sufixo excluído", skips(plan)["foto_2025.jpg"][0])
        self.assertIn("sufixo excluído", skips(plan)["clipe_final.mp4"][0])

    def test_exclusion_skips_all_operations_on_original_name(self):
        args = opts(
            add_prefix="novo_", add_suffix="_2026",
            replace=[("IMG_", "")], exclude_prefix=["IMG_"],
        )
        plan = self.collect_from(["IMG_foto.jpg", "normal.jpg"], args)
        self.assertEqual(changes(plan), {"normal.jpg": "novo_normal_2026.jpg"})
        self.assertIn("IMG_foto.jpg", skips(plan))

    def test_marker_after_replace_does_not_trigger_original_name_exclusion(self):
        args = opts(replace=[("antigo_", "IMG_")], exclude_prefix=["IMG_"])
        plan = self.collect_from(["antigo_foto.jpg"], args)
        self.assertEqual(changes(plan), {"antigo_foto.jpg": "IMG_foto.jpg"})

    def test_prefix_and_suffix_combination_is_or(self):
        args = opts(add_prefix="novo_", exclude_prefix=["IMG_"], exclude_suffix=["_final"])
        plan = self.collect_from(["IMG_a.jpg", "b_final.jpg", "c.jpg"], args)
        self.assertEqual(changes(plan), {"c.jpg": "novo_c.jpg"})
        self.assertEqual(len(skips(plan)), 2)

    def test_case_sensitive_unless_ignore_case(self):
        args = opts(add_prefix="novo_", exclude_prefix=["img_"])
        plan = self.collect_from(["IMG_a.jpg"], args)
        self.assertEqual(changes(plan), {"IMG_a.jpg": "novo_IMG_a.jpg"})
        args.ignore_case = True
        plan = self.collect_from(["IMG_a.jpg"], args)
        self.assertNotIn("IMG_a.jpg", changes(plan))
        self.assertIn("prefixo excluído", skips(plan)["IMG_a.jpg"][0])

    def test_exclusion_applies_to_folders_when_enabled(self):
        args = opts(add_prefix="novo_", include_folders=True, exclude_prefix=["IMG_"])
        with patch.object(m, "list_dir", return_value=[("IMG_pasta", True), ("pasta", True)]):
            plan = m.collect("/Fotos", args)
        self.assertEqual(changes(plan), {"pasta": "novo_pasta"})
        self.assertIn("IMG_pasta", skips(plan))

    def test_count_filters_respect_exclusions(self):
        args = opts(exclude_prefix=["IMG_"], exclude_suffix=["_final"])
        self.assertFalse(m.passes_filters("IMG_a.jpg", False, args))
        self.assertFalse(m.passes_filters("a_final.jpg", False, args))
        self.assertTrue(m.passes_filters("a.jpg", False, args))
        self.assertTrue(m.passes_filters("a.jpg", False, opts()))

    def test_extension_is_not_considered_a_suffix(self):
        args = opts(exclude_suffix=[".jpg"])
        self.assertIsNone(m.excluded_affix("foto.jpg", False, args))
        self.assertEqual(m.excluded_affix("foto.jpg.jpg", False, args), "sufixo excluído '.jpg'")

    def test_empty_marker_is_rejected_before_login(self):
        proc = subprocess.run(
            [sys.executable, "mega_renamer.py", "/Fotos", "--add-prefix", "novo_",
             "--exclude-prefix", ""],
            capture_output=True, text=True,
        )
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("não aceita valor vazio", proc.stderr)


if __name__ == "__main__":
    unittest.main()
