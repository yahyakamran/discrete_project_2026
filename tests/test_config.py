import unittest

import config


class ConfigurationTests(unittest.TestCase):
    def test_exact_group_members_and_section(self):
        self.assertEqual(
            config.MEMBERS,
            [
                {"name": "Muhammad Yahya Kamran", "roll_number": "25K-0874"},
                {"name": "Muhammad Abdullah", "roll_number": "25I-0014"},
            ],
        )
        self.assertEqual(config.SECTION, "B")
        self.assertEqual(len(config.MEMBERS), 2)

    def test_derived_parameters(self):
        self.assertEqual(config.R, 888)
        self.assertEqual(config.PAIR_INDEX, 128)
        self.assertEqual(config.DEPARTMENT_INDICES, (8, 13))
        self.assertEqual(config.NUM_RANDOM_NETWORKS, 40)
        self.assertEqual(config.SWAP_FACTOR, 5)
        self.assertEqual(config.RANDOM_SEED, 888)

    def test_department_indices_are_positions_not_department_ids(self):
        self.assertIn((8, 13), config.ALL_TOP20_PAIRS)
        self.assertEqual(config.ALL_TOP20_PAIRS[config.PAIR_INDEX], (8, 13))


if __name__ == "__main__":
    unittest.main()
