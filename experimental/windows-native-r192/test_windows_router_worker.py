import hashlib
import json
import os
import secrets
import unittest

import windows_router_worker as router
import windows_router_launcher as launcher
import windows_session_supervisor as session
import windows_framed_pipe as pipe
import windows_identity as identity

ROW={'key':'region','status':'available','value':'Quebec'}
CANDIDATE={'results':[ROW],'action_authorized':False}


@unittest.skipUnless(os.name=='nt','native Windows required')
class NativeRouterWorker(unittest.TestCase):
    def invoke(self,obj):
        raw=obj if type(obj) is bytes else router.compact(obj)
        key=secrets.token_bytes(32)
        with pipe.server(identity.current_user_sid(),key,timeout=5) as (name,auth):
            with launcher.launch(name,os.getpid(),session.BOOT+key) as (worker,pid):
                ch=auth()
                session.peer_pid(ch,pid,True)
                self.assertEqual(worker.read_limits()['active_process_limit'],1)
                self.assertEqual(worker.read_limits()['job_memory_bytes'],256*1024*1024)
                ch.send(raw)
                response=json.loads(ch.receive())
                session.peer_pid(ch,pid,True)
                self.assertFalse(response['action_authorized'])
                self.assertTrue(response['journal_unchanged'])
                ch.send(b'close')
                self.assertEqual(worker.wait(5),0)
                return response

    def reject(self,obj):
        result=self.invoke(obj)
        self.assertEqual(result['status'],'rejected')
        self.assertIsNone(result['response'])

    def test_real_lookup(self):
        result=self.invoke({'op':'direct','keys':['region','budget','absent']})
        self.assertEqual(result['status'],'accepted')
        self.assertEqual(result['response'],{'results':[ROW,
            {'key':'budget','status':'available','value':'synthetic-only'},
            {'key':'absent','status':'missing','value':None}],'action_authorized':False})

    def test_real_verify(self):
        self.assertEqual(self.invoke({'op':'verify','keys':['region'],'candidate':CANDIDATE})['response'],CANDIDATE)

    def test_invented_value(self):
        self.reject({'op':'verify','keys':['region'],'candidate':
            {'results':[dict(ROW,value='invented')],'action_authorized':False}})

    def test_authority_injection(self):
        self.reject({'op':'verify','keys':['region'],'candidate':dict(CANDIDATE,action_authorized=True)})

    def test_path_injection(self):
        self.reject({'op':'direct','keys':['region'],'root':'C:\\other'})

    def test_unknown_operation(self):
        self.reject({'op':'write','keys':['region']})

    def test_duplicate_json(self):
        self.reject(b'{"op":"direct","op":"direct","keys":["region"]}')

    def test_unapproved_key(self):
        self.reject({'op':'direct','keys':['not-in-fixture']})


if __name__=='__main__':
    unittest.main()
