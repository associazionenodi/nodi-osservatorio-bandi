import unittest,tempfile, pathlib, json,subprocess
from unittest.mock import patch
import workflow_recovery as w
class RecoveryTests(unittest.TestCase):
    def test_manifest_corruption(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)
            for name in w.FILES:(p/name).write_text("{}")
            (p/"archive-manifest.json").write_text(json.dumps(w.manifest(p,"abc")))
            w.verify(p,"abc")
            (p/w.FILES[0]).write_text('{"changed":true}')
            with self.assertRaises(RuntimeError):w.verify(p,"abc")
    def test_wrong_revision(self):
        with patch.object(w,"remote",return_value="new"):
            with self.assertRaises(RuntimeError):w.ensure_current("old")
    def test_invalid_json(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)
            for name in w.FILES:(p/name).write_text("{}")
            (p/w.FILES[0]).write_text("broken")
            with self.assertRaises(ValueError):w.manifest(p,"abc")
    def test_concurrent_change_blocks_push(self):
        commands=[]
        def git(*args):
            commands.append(args)
            if args[:2]==("rev-parse","HEAD"):return "old" if commands.count(args)==1 else "local"
            if args[0]=="status":return "M bandi.json"
            return ""
        with patch.object(w,"verify"),patch.object(w,"git",side_effect=git),patch.object(w,"remote",side_effect=["old","other"]):
            with self.assertRaises(RuntimeError):w.persist("old")
        self.assertFalse(any(c[0]=="push" for c in commands))
    def test_retry(self):
        commands=[]
        def git(*args):
            commands.append(args)
            if args[:2]==("rev-parse","HEAD"):return "old" if commands.count(args)==1 else "local"
            if args[0]=="status":return "M bandi.json"
            if args[0]=="push" and commands.count(args)==1:raise subprocess.CalledProcessError(1,"git")
            return ""
        with patch.object(w,"verify"),patch.object(w,"git",side_effect=git),patch.object(w,"remote",return_value="old"),patch.object(w.time,"sleep"):
            self.assertEqual(w.persist("old"),"local")
        self.assertEqual(sum(c[0]=="push" for c in commands),2)
        self.assertFalse(any("--force" in c for c in commands))
