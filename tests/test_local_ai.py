import unittest, socket, os
from pathlib import Path
from unittest.mock import patch
import local_ai as ai

class Isolation(unittest.TestCase):
    def test_port(self):
        with socket.socket() as used:
            used.bind(('127.0.0.1',0))
            self.assertNotIn(ai.free_port(used.getsockname()[1]),[used.getsockname()[1],11434])
        self.assertNotEqual(ai.free_port(11434),11434)
    def test_environment(self):
        with patch.dict(os.environ,{'OLLAMA_HOST':'foreign','OLLAMA_MODELS':'other','OLLAMA_REMOTES':'elsewhere'}):
            env=ai.child_env(11435)
            self.assertEqual(os.environ['OLLAMA_MODELS'],'other')
            self.assertEqual(env['OLLAMA_HOST'],'127.0.0.1:11435')
            self.assertEqual(env['OLLAMA_NO_CLOUD'],'1')
            self.assertTrue(Path(env['OLLAMA_MODELS']).is_relative_to(ai.ROOT))
            self.assertEqual(env['OLLAMA_MAX_LOADED_MODELS'],'1')
            self.assertNotIn('OLLAMA_REMOTES',env)
    def test_router(self):
        self.assertEqual(ai.choose(False,[ai.SMALL,ai.BIG],5000,3900,None)[0],ai.SMALL)
        self.assertEqual(ai.choose(True,[ai.SMALL,ai.BIG],5000,3900,None)[0],ai.BIG)
        self.assertEqual(ai.choose(True,[ai.SMALL,ai.BIG],1500,200,None)[0],ai.SMALL)
        self.assertEqual(ai.choose(False,[ai.SMALL,ai.BIG],5000,3900,ai.BIG)[0],ai.BIG)
        self.assertRaises(ValueError,ai.choose,True,['remote:cloud'],5000,3900,None)
    def test_pressure_hold(self):
        self.assertEqual(ai.choose(True,[ai.BIG,ai.SMALL],3200,1800,ai.SMALL)[0],ai.SMALL)
        self.assertEqual(ai.choose(True,[ai.BIG,ai.SMALL],900,3800,None)[0],ai.SMALL)
    def test_model_pinning(self):
        self.assertFalse(ai.approved({'name':ai.SMALL,'digest':'wrong'}))
        self.assertFalse(ai.approved({'name':'other','digest':'wrong'}))
