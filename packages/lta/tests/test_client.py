from datetime import datetime

from lta.client import normalize_arrivals
from lta.models import ArrivalStatus


def test_normalize_arrivals_with_services():
    payload = {
        "BusStopCode": "83139",
        "Services": [
            {
                "ServiceNo": "15",
                "Operator": "GAS",
                "NextBus": {
                    "EstimatedArrival": "2026-07-03T10:05:00+08:00",
                    "Monitored": 1,
                    "Load": "SEA",
                    "Feature": "WAB",
                    "Type": "SD",
                },
                "NextBus2": {},
                "NextBus3": {},
            }
        ],
    }

    result = normalize_arrivals(
        "83139",
        payload,
        fetched_at=datetime.fromisoformat("2026-07-03T10:00:00+08:00"),
    )

    assert result.status == ArrivalStatus.IN_SERVICE
    assert result.stop_code == "83139"
    assert len(result.services) == 1
    assert result.services[0].service_no == "15"
    assert len(result.services[0].buses) == 1
    assert result.services[0].buses[0].wheelchair_accessible is True


def test_normalize_arrivals_empty_payload():
    result = normalize_arrivals("83139", None)
    assert result.status == ArrivalStatus.NO_BUSES
    assert result.services == []
