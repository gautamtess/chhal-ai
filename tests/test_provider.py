"""Transport contract only. No credentials or external requests during unit tests."""
import json
import unittest
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor
import model

class TransportTests(unittest.TestCase):
    def setUp(self):
        patcher=patch('model.http.client.HTTPSConnection')
        self.factory=patcher.start()
        self.addCleanup(patcher.stop)
        self.client=self.factory.return_value
        self.response=self.client.getresponse.return_value
        self.response.status=200
        self.response.read.return_value=b'{"choices":[{"finish_reason":"stop","message":{"content":"Hello!"}}]}'
        keys=patch.object(model,'groq_key',return_value='example-test-value')
        self.key=keys.start()
        self.addCleanup(keys.stop)

    def call(self):
        with model.provider('groq',api_key=self.key.return_value) as stats:
            result=model.generate('Style','Greetings')
            self.assertEqual(stats['calls'],1)
            return result

    def test_payload(self):
        self.assertEqual(self.call(),'Hello!')
        self.factory.assert_called_once_with('api.groq.com',timeout=30)
        method,path,body,headers=self.client.request.call_args.args
        self.assertEqual((method,path),('POST','/openai/v1/chat/completions'))
        self.assertEqual(headers['Authorization'],'Bearer example-test-value')
        self.assertNotIn('example-test-value',body)
        self.assertEqual(json.loads(body)['model'],'openai/gpt-oss-20b')
        self.client.close.assert_called_once()
        self.assertIsNone(model._request.get())

    def test_denied_or_limited(self):
        for code in (401,403,429,500,302):
            self.response.status=code
            with self.assertRaises(RuntimeError) as failure:
                self.call()
            self.assertNotIn('example-test-value',str(failure.exception))
            self.assertIsNone(model._request.get())
        self.response.read.assert_not_called()

    def test_model_selection(self):
        for key,model_id in model.GROQ_MODELS.items():
            with model.provider(key,api_key=self.key.return_value):
                model.generate('Style','Hi')
            payload=json.loads(self.client.request.call_args.args[2])
            self.assertEqual(payload['model'],model_id)
            self.assertEqual('reasoning_effort' in payload,key!='groqAllam')
        with self.assertRaises(ValueError), model.provider('arbitrary'):
            self.fail('unlisted model accepted')

    def test_legacy_key_is_never_a_fallback(self):
        with model.provider('groq'), self.assertRaises(RuntimeError):
            model.generate('Style','Hello')
        self.key.assert_not_called()
        self.factory.assert_not_called()

    def test_key_validation(self):
        self.response.read.return_value=b'{"data":[{"id":"model"}]}'
        model.validate_key('test-value')
        self.client.request.assert_called_once_with('GET','/openai/v1/models',
            headers={'Authorization':'Bearer test-value'})
        for status in (401,403,429,500,302):
            self.response.status=status
            with self.assertRaises(RuntimeError) as failure:
                model.validate_key('test-value')
            self.assertNotIn('test-value',str(failure.exception))

    def test_missing_key(self):
        self.key.return_value=''
        with self.assertRaises(RuntimeError):
            self.call()
        self.factory.assert_not_called()

    def test_bad_response(self):
        for payload in (b'{}',b'invalid',b'{"choices":[{"finish_reason":"length","message":{"content":"cut"}}]}'):
            self.response.read.return_value=payload
            with self.assertRaises(RuntimeError):
                self.call()

    def test_isolation(self):
        with model.provider('groq'), ThreadPoolExecutor(1) as pool:
            self.assertIsNone(pool.submit(model._request.get).result())
            with model.provider('local'):
                self.assertEqual(model._request.get()['provider'],'local')
            self.assertEqual(model._request.get()['provider'],'groq')
