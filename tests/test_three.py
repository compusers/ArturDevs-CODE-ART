import unittest
from studio.three.bridge import validate

class Technical(unittest.TestCase):
    def test_contract(self):
        for bad in [0,False,18001,3.5]:
            self.assertRaises(ValueError,validate,dict(kind='model',frames=bad))
        self.assertRaises(ValueError,validate,dict(kind='model',frames=3,script='bad'))
