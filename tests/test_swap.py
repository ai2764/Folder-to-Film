import unittest
from unittest.mock import Mock, patch
from provider import Provider
import bridge

local=Provider('http://127.0.0.1:1234/v1','my-agent',key_env='')

def reply(*ids):
    r=Mock(status_code=200)
    r.json.return_value={'models':[{'key':'gemma','loaded_instances':[{'id':i} for i in ids]}]}
    return r

class Release(unittest.TestCase):
    def test_one_instance(self):
        with patch('requests.get',side_effect=[reply('my-agent','other'),reply('other')]),patch('requests.post',return_value=reply()) as post:
            self.assertEqual(bridge.unload_lm(local),'Unloaded my-agent')
            self.assertEqual(post.call_args.kwargs['json'],{'instance_id':'my-agent'})
            self.assertFalse(post.call_args.kwargs['allow_redirects'])
    def test_absent(self):
        with patch('requests.get',return_value=reply('other')),patch('requests.post') as post:
            bridge.unload_lm(local)
            post.assert_not_called()
    def test_remote(self):
        with self.assertRaises(ValueError),patch('requests.get',side_effect=AssertionError):
            bridge.unload_lm(Provider('https://server.test/v1','my-agent'))
    def test_ambiguous(self):
        with self.assertRaises(ValueError),patch('requests.get',return_value=reply('a','b')):
            bridge.unload_lm(Provider(local.base_url,'gemma',key_env=''))
    def test_no_confirmation(self):
        with patch('requests.get',return_value=reply('my-agent')),patch('requests.post',return_value=reply()),self.assertRaises(RuntimeError):
            bridge.unload_lm(local,timeout=0)
