import json
import threading
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest
from performance.run_benchmark import (
    MockAyonServer,
    _record_measurement_markers,
    extract_json,
    median_result,
)

EXPECTED_RESPONSE_COUNT = 2
EXPECTED_MEDIAN_WALL_MS = 12.0
EXPECTED_HTTP_VERSION = 11


def test_extract_json_uses_the_metrics_line() -> None:
    result = extract_json('logger output\n{"scenario":"mapping","wall_ms":1.25}\n')

    assert result == {"scenario": "mapping", "wall_ms": 1.25}


def test_median_result_preserves_case_labels() -> None:
    result = median_result(
        [
            {"scenario": "resolver", "phase": "warm", "api_mode": "", "wall_ms": 10.0},
            {"scenario": "resolver", "phase": "warm", "api_mode": "", "wall_ms": 14.0},
        ]
    )

    assert result["scenario"] == "resolver"
    assert result["phase"] == "warm"
    assert result["wall_ms"] == EXPECTED_MEDIAN_WALL_MS


def test_median_result_rejects_divergent_workload_results() -> None:
    with pytest.raises(ValueError, match="checksum changed"):
        median_result(
            [
                {
                    "scenario": "resolver",
                    "phase": "warm",
                    "api_mode": "",
                    "operations": 10,
                    "resolved": 10,
                    "checksum": 1,
                    "wall_ms": 10.0,
                },
                {
                    "scenario": "resolver",
                    "phase": "warm",
                    "api_mode": "",
                    "operations": 10,
                    "resolved": 10,
                    "checksum": 2,
                    "wall_ms": 11.0,
                },
            ]
        )


def test_mock_server_matches_ayon_resolve_contract() -> None:
    server = MockAyonServer(0.0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        request = Request(  # noqa: S310 - URL is local mock server
            f"{server.url}/api/resolve?pathOnly=true",
            data=json.dumps({"uris": ["ayon://bench/a", "ayon://bench/b"]}).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urlopen(request) as response:  # noqa: S310 - URL is local mock server
            payload = json.load(response)

        assert response.version == EXPECTED_HTTP_VERSION
        assert len(payload) == EXPECTED_RESPONSE_COUNT
        assert payload[0]["uri"] == "ayon://bench/a"
        assert payload[0]["entities"][0]["filePath"].endswith(".usd")
        assert server.state.snapshot() == (1, EXPECTED_RESPONSE_COUNT)
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_mock_state_separates_measured_requests() -> None:
    server = MockAyonServer(0.0)
    server.state.mark_measurement_start()
    server.state.record(3)
    server.state.mark_measurement_end()

    assert server.state.snapshot() == (1, 3)
    assert server.state.measured_snapshot() == (1, 3)


def test_mock_server_rejects_wrong_route_and_missing_uris() -> None:
    server = MockAyonServer(0.0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        for path, payload in (
            ("/api/not-resolve", {"uris": ["ayon://bench/a"]}),
            ("/api/resolve", {}),
        ):
            request = Request(
                f"{server.url}{path}",
                data=json.dumps(payload).encode(),
                headers={"Content-Type": "application/json"},
            )
            with pytest.raises(HTTPError) as error:
                urlopen(request)  # noqa: S310 - URL is local mock server
            assert error.value.code in {400, 404}
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_phase_markers_acknowledge_short_measured_batches(tmp_path) -> None:
    server = MockAyonServer(0.0)
    marker_file = tmp_path / "markers.txt"
    acknowledgement_file = tmp_path / "acknowledgements.txt"
    acknowledged = set()

    marker_file.write_text("measurement-start\n", encoding="utf-8")
    _record_measurement_markers(
        server, marker_file, acknowledgement_file, acknowledged
    )
    server.state.record(3)
    marker_file.write_text(
        "measurement-start\nmeasurement-end\n", encoding="utf-8"
    )
    _record_measurement_markers(
        server, marker_file, acknowledgement_file, acknowledged
    )

    assert server.state.measured_snapshot() == (1, 3)
    assert acknowledgement_file.read_text(encoding="utf-8").splitlines() == [
        "measurement-start",
        "measurement-end",
    ]
