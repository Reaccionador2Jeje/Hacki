import unittest

from hacki.security.approval import ApprovalGate


class ApprovalGateTests(unittest.TestCase):
    def test_write_requires_explicit_confirmation(self):
        gate = ApprovalGate()
        pending = gate.request("owner/repo", "create_file", "Add README")
        self.assertFalse(gate.approve(pending.approval_id, user_confirmed=False))
        with self.assertRaises(PermissionError):
            gate.consume(pending.approval_id)

    def test_approval_is_one_time(self):
        gate = ApprovalGate()
        pending = gate.request("owner/repo", "create_file", "Add README")
        self.assertTrue(gate.approve(pending.approval_id, user_confirmed=True))
        self.assertEqual(gate.consume(pending.approval_id), pending)
        with self.assertRaises(PermissionError):
            gate.consume(pending.approval_id)


if __name__ == "__main__":
    unittest.main()
