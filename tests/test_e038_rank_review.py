"""Named-rank review changes only the display prefix of a matching rank."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from e038_rank_review import canonical_label


class RankReview(unittest.TestCase):
    def test_matching_prefix_drops_and_other_differences_survive(self):
        self.assertEqual(canonical_label('superkingdom', 'd__Bacteria'), 'Bacteria')
        self.assertEqual(canonical_label('genus', 'g__Blautia_A'), 'Blautia_A')
        self.assertEqual(canonical_label('genus', 'f__Blautia'), 'f__Blautia')
        self.assertEqual(canonical_label('genus', 'Blautia'), 'Blautia')
        self.assertNotEqual(canonical_label('species', 's__Foo sp1234'), 'Foo major')


if __name__ == '__main__':
    unittest.main()
