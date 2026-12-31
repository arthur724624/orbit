import unittest
import inference as ai
from unittest.mock import patch

class Switch(unittest.TestCase):
    def test_reclaim_own_only(self):
        self.assertEqual(ai.reclaimable([dict(model=ai.SMALL,vram=1350*1048576)],ai.BIG),1350)
        self.assertEqual(ai.reclaimable([dict(model=ai.BIG,vram=2900*1048576)],ai.BIG),0)
        self.assertEqual(ai.reclaimable([dict(model='unknown',vram=2400*1048576)],ai.SMALL),0)
    def test_low_vram_dont_force(self):
        self.assertIsNone(ai.gpu_plan({'vram':4096,'free_vram':600},ai.BIG,1200))
        self.assertEqual(ai.gpu_plan({'vram':4096,'free_vram':2400},ai.BIG,1350),32)
        self.assertIsNone(ai.gpu_plan({'vram':None,'free_vram':None},ai.BIG,0))
    def test_release_before_switch(self):
        with patch.object(ai,'loaded',side_effect=[[{'model':ai.SMALL}],[]]),patch.object(ai,'request') as post:
            ai.release_before_switch(ai.BIG)
            post.assert_called_once_with('/api/generate',dict(model=ai.SMALL,keep_alive=0,stream=False),timeout=15)
        with patch.object(ai,'loaded',return_value=[dict(model=ai.BIG)]),patch.object(ai,'request') as post:
            ai.release_before_switch(ai.BIG)
            post.assert_not_called()
    def test_auto_fallback(self):
        # Injected memory failure only. Never counts as live model evidence.
        calls=[]
        def generate(path,payload,timeout):
            calls.append(payload['model'])
            if len(calls)==1:raise ai.ModelError('Insufficient memory')
            return dict(metrics={'model':payload['model']},response='test')
        data=dict(model='auto',complex=True,prompt='test',system='test')
        with patch.object(ai,'SERVICE',ai.SERVICE.__class__()),patch.object(ai,'names',return_value=[ai.BIG,ai.SMALL]),patch.object(ai,'request',return_value={'model_info':{'type':'test'}}),patch.object(ai,'loaded',return_value=[]):
            ai.SERVICE.hardware=lambda *a,**k:dict(free_ram=5000,free_vram=3900,vram=4096)
            ai.infer(data,generate)
        self.assertEqual(calls,[ai.BIG,ai.SMALL])
        self.assertEqual(data['metrics']['model'],ai.SMALL)