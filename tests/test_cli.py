import json

from geoverify.cli import main

PARCEL = {
    "bbl": "1000010002", "address": "12 EAST 10 STREET", "building_sqft": 5000,
    "year_built": 1910, "num_buildings": 1,
    "shape": {"type": "Polygon", "coordinates": [[
        [-73.9800, 40.7500], [-73.9799, 40.7500], [-73.9799, 40.7502],
        [-73.9800, 40.7502], [-73.9800, 40.7500]]]},
}
CLAIMS = """id,address,bbl,lat,lon,building_sqft,year_built
good,12 East 10th Street,1000010002,40.7501,-73.97995,5000,1910
big,12 East 10th Street,1000010002,40.7501,-73.97995,9000,1910
bare,,1000010002,,,,
broken,12 East 10th Street,1000010002,40.7501,-73.97995,lots,1910
"""


def test_every_record_gets_one_result(tmp_path, capsys):
    (tmp_path / "claims.csv").write_text(CLAIMS)
    (tmp_path / "parcels.jsonl").write_text(json.dumps(PARCEL) + "\n")
    assert main([str(tmp_path / "claims.csv"), "--parcels", str(tmp_path / "parcels.jsonl")]) == 0
    results = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert {r["claim_id"]: r["status"] for r in results} == {
        "good": "verified", "big": "discrepancy_flagged",
        "bare": "insufficient_data", "broken": "processing_error",
    }
