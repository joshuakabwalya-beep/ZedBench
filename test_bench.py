import io, json, tempfile, unittest
from unittest.mock import patch
import bench as b

class Pilot(unittest.TestCase):
    def setUp(self):
        quiet=patch("builtins.print")
        quiet.start()
        self.addCleanup(quiet.stop)
        self.db=b.connect(':memory:')
        self.addCleanup(self.db.close)
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder=b.Path(tmp.name)
    def page(self):
        b.report(self.db,self.folder)
        return (self.folder/'index.html').read_text()
    def test_empty(self):
        self.assertIn('No live responses',self.page())
    def test_adapters(self):
        for p in b.MODELS:
            data={'choices':[{'message':{'content':'6'},'finish_reason':'stop'}]}
            with patch('bench.request.urlopen',return_value=io.BytesIO(json.dumps(data).encode())) as call:
                self.assertEqual(b.fetch(p,'test',b.QUESTIONS[0])[0],'6')
                req=call.call_args.args[0]
                self.assertEqual(req.full_url,b.URLS[p])
                self.assertEqual(json.loads(req.data)['model'],b.MODELS[p])
    def test_truncated(self):
        with patch('bench.request.urlopen',return_value=io.BytesIO(b'{"choices":[{"message":{"content":"6"},"finish_reason":"length"}]}')):
            with self.assertRaises(ValueError): b.fetch('groq','test',b.QUESTIONS[0])
    @patch.dict('os.environ',GROQ_API_KEY='test')
    def test_resume(self):
        with patch('bench.fetch',side_effect=[('<script>',1,None),TimeoutError(),('15',1,1)]):
            self.assertTrue(b.run(self.db,'groq',1))
            self.assertFalse(b.run(self.db,'groq',1))
            self.assertTrue(b.run(self.db,'groq',1))
        self.assertEqual(list(map(b.score,b.rows(self.db))),[0,1])
        self.assertIn('Unranked',self.page())
        self.assertIn('&lt;script&gt;',self.page())
    def test_review(self):
        for i,q in enumerate(b.QUESTIONS):
            self.db.execute("INSERT INTO answers(version,provider,model,n,response) VALUES(?,?,?,?,?)",(b.VERSION,'test','fixture',i,q[2]))
        self.assertIn('Unranked',self.page())
        with patch('builtins.input',return_value='1'),patch('builtins.print'):
            b.review(self.db)
        self.assertIn('28/28',self.page())
    def test_budget(self):
        self.assertEqual([int(q[2]) for q in b.QUESTIONS[:5]],[25-(100-36-25-20),45//3,320-195-28,59//12,80-20-3])
