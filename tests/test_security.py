import unittest
from security.controls import clear_fdm_session, get_security_config, verify_private_deployment

class SecurityTests(unittest.TestCase):
    def test_default_strict_private(self):
        c = get_security_config({})
        self.assertEqual(c["security_mode"], "strict")
        self.assertEqual(c["deployment_access"], "private")
    def test_fail_closed_public(self):
        self.assertFalse(verify_private_deployment({"security_mode":"strict","deployment_access":"public"})[0])
    def test_accept_private(self):
        self.assertTrue(verify_private_deployment({"security_mode":"strict","deployment_access":"private"})[0])
    def test_clear_session(self):
        state = {"fdm_result": 1, "fdm_ai_report": 2, "keep": 3}
        self.assertEqual(clear_fdm_session(state), 2)
        self.assertEqual(state, {"keep": 3})

if __name__ == "__main__":
    unittest.main()
