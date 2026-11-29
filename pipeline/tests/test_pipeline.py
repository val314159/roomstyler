import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from pipeline import Pipeline

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.p = Pipeline(self.tmp.name)
        data = io.BytesIO()
        Image.new('RGB', (20, 20), 'white').save(data, format='PNG')
        data.seek(0)
        self.p.upload(data)

    def run_stage(self, n):
        self.p.begin(n)
        self.p.run(n, {})

    def test_linear(self):
        with self.assertRaises(ValueError): self.p.begin(3)
        self.p.skip(1)
        self.p.skip(2)
        self.run_stage(3)
        self.assertEqual(self.p.latest(), 4)
        self.assertEqual(self.p.input(3), self.p.original)
        self.run_stage(4)
        self.assertEqual(self.p.input(4), self.p.steps[2]['output'])
        self.assertEqual((self.p.root/self.p.steps[3]['output']).read_bytes(), (self.p.root/self.p.original).read_bytes())
        self.run_stage(3)
        self.assertIsNone(self.p.steps[3])
        self.assertEqual(self.p.steps[0]['status'], 'skipped')

    def test_failure_preserves(self):
        self.p.skip(1)
        self.p.skip(2)
        self.run_stage(3)
        self.run_stage(4)
        before = self.p.steps.copy()
        with patch('pipeline.stage.process', side_effect=RuntimeError('failure')):
            self.run_stage(3)
        self.assertEqual(before, self.p.steps)
        self.assertEqual(self.p.error['stage'], 3)

    def test_removal(self):
        mask = self.p.root/'mask.png'
        Image.new('L',(20,20),255).save(mask)
        self.p.begin(1)
        self.p.run(1,{},mask.name)
        self.assertEqual(self.p.steps[0]['status'],'completed')
        self.assertTrue(mask.exists())

    def test_prompts_and_options(self):
        self.p.skip(1)
        self.p.begin(2)
        self.p.run(2, {'style':'midcentury', 'prompt':''})
        self.assertIn('mid-century modern', self.p.steps[1]['metadata']['prompt'])
        self.p.begin(3)
        opts = {'room_type':'home_office','style':'coastal','furnishing':'full','custom_notes':'Add a lamp.','seed':42}
        self.p.run(3, opts)
        rec = self.p.steps[2]
        self.assertEqual(rec['options'], opts)
        self.assertIn('home office', rec['metadata']['prompt'])
        self.assertIn('Add a lamp.', rec['metadata']['prompt'])

    def test_output_normalization_and_report(self):
        self.p.skip(1)
        def smaller(src, dst, original, options):
            Image.new('RGB',(10,10),'red').save(dst)
            return {'prompt':'test'}
        with patch('pipeline.restyle.process', side_effect=smaller):
            self.run_stage(2)
        with Image.open(self.p.root/self.p.steps[1]['output']) as im:
            self.assertEqual(im.size,(20,20))
        self.p.skip(3)
        def correction(src, dst, original, options):
            self.assertEqual(original,self.p.root/self.p.original)
            Image.open(src).save(dst)
            return {'reference_coverage_pct':37.66,'reference_match':True,'lab_a_shift':-3,'lab_b_shift':-10.5}
        with patch('pipeline.finish.process',side_effect=correction):
            self.run_stage(4)
        self.assertEqual(self.p.steps[3]['metadata']['reference_coverage_pct'],37.66)

if __name__ == '__main__': unittest.main()
