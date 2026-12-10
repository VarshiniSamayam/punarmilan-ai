import unittest
from backend.match import score
from backend import reunion

def item(**kwargs):
    return dict(dict(category="Bottle",dna={},description="matte blue bottle with silver cap",distinctive="silver cap",location="Library",when="",memory=[]),**kwargs)

class DomainTests(unittest.TestCase):
    def test_missing_visual_data_and_exact_clues(self):
        result=score(item(),item())
        self.assertEqual(result["score"],100)
        self.assertIn("Visual DNA",result["missing"])

    def test_category_and_timestamp_exclusion(self):
        self.assertIsNone(score(item(),item(category="Bag")))
        self.assertIsNone(score(item(when="2026-12-10T16:00"),item(when="2026-12-10T10:00")))

    def test_location_and_memory(self):
        found=item(location="Cafeteria")
        lower=score(item(),found)
        higher=score(item(memory=[{"place":"Cafeteria","confirmed":True}]),found)
        self.assertLess(lower["score"],higher["score"])

    def test_geographic_distance_without_place_names(self):
        lost=item(location="",coordinates={"latitude":17.4,"longitude":78.4})
        near=item(location="",coordinates={"latitude":17.401,"longitude":78.4})
        far=item(location="",coordinates={"latitude":17.5,"longitude":78.4})
        self.assertGreater(score(lost,near)["score"],score(lost,far)["score"])

    def test_expired_and_single_use_code(self):
        code,record=reunion.issue("Public library")
        record["expires"]=0
        self.assertFalse(reunion.redeem(record,code))
        code,record=reunion.issue("Public library")
        self.assertTrue(reunion.redeem(record,code))
        self.assertFalse(reunion.redeem(record,code))

    def test_pass_locks_after_five_failures(self):
        code,record=reunion.issue("Public library")
        for _ in range(5):
            self.assertFalse(reunion.redeem(record,"wrong"))
        self.assertFalse(reunion.redeem(record,code))

if __name__=="__main__":
    unittest.main()
