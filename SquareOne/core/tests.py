from django.test import TestCase
from .services import ScoringService, GraphService
import math

class ScoringServiceTest(TestCase):
    def test_credibility_decay(self):
        """
        Verify P(t) = P_base * (1 + r)^t
        Implementation: penalty = base * (days ** 1.5)
        """
        base = 10.0
        
        # Test 0 days
        self.assertEqual(ScoringService.calculate_decay_penalty(base, 0), 0.0)
        
        # Test 1 day: 10 * 1^1.5 = 10
        self.assertEqual(ScoringService.calculate_decay_penalty(base, 1), 10.0)
        
        # Test 4 days: 10 * 4^1.5 = 10 * 8 = 80
        self.assertEqual(ScoringService.calculate_decay_penalty(base, 4), 80.0)

    def test_sybil_damper(self):
        """
        Verify E = (log10(Amount) * 10) * (0.5 ^ k)
        """
        amount = 100.0 # log10(100) = 2
        
        # k=0: 20 * 1 = 20
        self.assertAlmostEqual(ScoringService.calculate_sybil_damper(amount, 0), 20.0)
        
        # k=1: 20 * 0.5 = 10
        self.assertAlmostEqual(ScoringService.calculate_sybil_damper(amount, 1), 10.0)
        
        # k=2: 20 * 0.25 = 5
        self.assertAlmostEqual(ScoringService.calculate_sybil_damper(amount, 2), 5.0)
        
        # Test Whale Damping
        # 10,000 => log=4 => Base=40
        self.assertAlmostEqual(ScoringService.calculate_sybil_damper(10000, 0), 40.0)
        # 1 => log=0 => Base=0
        self.assertAlmostEqual(ScoringService.calculate_sybil_damper(1, 0), 0.0)

class GraphServiceTest(TestCase):
    def test_simplify_debts_simple(self):
        # A owns B 10, B owes C 10, C owes A 10. Net should be 0.
        # Balances: A: 0, B: 0, C: 0.
        # Graph Simplification works on NET balances.
        # If A->B 10, A is -10, B is +10.
        # If B->C 10, B is -10, C is +10.
        # If C->A 10, C is -10, A is +10.
        # Net:
        # A: -10 + 10 = 0
        # B: +10 - 10 = 0
        # C: +10 - 10 = 0
        
        balances = {1: 0, 2: 0, 3: 0}
        txs = GraphService.simplify_debts(balances)
        self.assertEqual(len(txs), 0)

    def test_simplify_debts_chain(self):
        # A->B 10, B->C 10.
        # A net: -10
        # B net: +10 - 10 = 0
        # C net: +10
        # Result should be A->C 10.
        
        balances = {
            1: -10.0, # A
            2: 0.0,   # B
            3: 10.0   # C
        }
        
        txs = GraphService.simplify_debts(balances)
        # Expecting [(1, 3, 10.0)]
        self.assertEqual(len(txs), 1)
        self.assertEqual(txs[0], (1, 3, 10.0))

    def test_simplify_debts_complex(self):
        # A->B 50, A->C 50.
        # A: -100
        # B: +50
        # C: +50
        # transactions: A->B 50, A->C 50 (or similar)
        
        balances = {
            1: -100.0,
            2: 50.0,
            3: 50.0
        }
        
        txs = GraphService.simplify_debts(balances)
        # Should be 2 transactions
        self.assertEqual(len(txs), 2)
        
        total_cleared = sum(t[2] for t in txs)
        self.assertEqual(total_cleared, 100.0)
