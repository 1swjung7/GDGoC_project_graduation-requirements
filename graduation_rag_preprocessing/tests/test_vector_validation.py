import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.validate_vector_db import classify_file_hashes


class VectorValidationTests(unittest.TestCase):
    def setUp(self):
        self.files = dict.fromkeys(["data/processed/rag_chunks.jsonl", "data/processed/structured_lookup.jsonl",
                                   "data/raw/graduation_requirements_2021_2025.json", "src/build_vector_db.py",
                                   "src/preprocess.py", "src/rag.py"], True)

    def test_serving_change_preserves_build_provenance_and_is_reported(self):
        self.files["src/rag.py"] = False
        result = classify_file_hashes(self.files)
        self.assertTrue(result["build_inputs_unchanged"])
        self.assertFalse(result["all_build_files_unchanged"])
        self.assertEqual(result["runtime_code_changes"], ["src/rag.py"])

    def test_changed_or_untracked_build_input_still_fails(self):
        for path in self.files:
            if path == "src/rag.py":
                continue
            with self.subTest(path=path):
                self.assertFalse(classify_file_hashes({**self.files, path: False})["build_inputs_unchanged"])
                self.assertFalse(classify_file_hashes({key: value for key, value in self.files.items() if key != path})["build_inputs_unchanged"])
