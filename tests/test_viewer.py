"""Tests for the FastAPI viewer."""

from pathlib import Path

from fastapi.testclient import TestClient

from egf.viewer.app import create_app


class TestViewerApp:
    """Tests for the FastAPI application."""

    def test_create_app(self, minimal_egf_path: Path) -> None:
        app = create_app(minimal_egf_path)
        assert app.title == "EGF Viewer"

    def test_index_page(self, minimal_egf_path: Path) -> None:
        app = create_app(minimal_egf_path)
        client = TestClient(app)
        response = client.get("/")
        assert response.status_code == 200
        assert "EGF Viewer" in response.text
        assert "<!DOCTYPE html>" in response.text


class TestViewerManifestEndpoint:
    """Tests for /api/manifest endpoint."""

    def test_get_manifest(self, minimal_egf_path: Path) -> None:
        app = create_app(minimal_egf_path)
        client = TestClient(app)
        response = client.get("/api/manifest")

        assert response.status_code == 200
        data = response.json()
        assert data["egf_version"] == "1.0.0"
        assert data["grading_id"] == "7c9e6679-7425-40de-944b-e07fc1f90ae7"
        assert "source" in data
        assert "statistics" in data
        assert data["source"]["max_grade"] == 5


class TestViewerGradesEndpoint:
    """Tests for /api/grades endpoints."""

    def test_list_grades(self, minimal_egf_path: Path) -> None:
        app = create_app(minimal_egf_path)
        client = TestClient(app)
        response = client.get("/api/grades")

        assert response.status_code == 200
        data = response.json()
        assert len(data["successful"]) == 1
        assert len(data["failed"]) == 0
        assert data["successful"][0]["submission_id"] == "sub_001"
        assert data["successful"][0]["grade"] == 4

    def test_list_grades_with_failed(self, egf_with_failed_grade_path: Path) -> None:
        app = create_app(egf_with_failed_grade_path)
        client = TestClient(app)
        response = client.get("/api/grades")

        assert response.status_code == 200
        data = response.json()
        assert len(data["successful"]) == 1
        assert len(data["failed"]) == 1
        assert data["failed"][0]["error_code"] == "content_policy_violation"

    def test_get_grade_details(self, minimal_egf_path: Path) -> None:
        app = create_app(minimal_egf_path)
        client = TestClient(app)
        response = client.get("/api/grades/sub_001")

        assert response.status_code == 200
        data = response.json()
        assert data["submission_id"] == "sub_001"
        assert data["failed"] is False
        assert data["grade"] == 4
        assert data["confidence"] == 0.9
        assert len(data["grade_distribution"]) == 6
        assert data["justification"] == "Good work"

    def test_get_failed_grade_details(self, egf_with_failed_grade_path: Path) -> None:
        app = create_app(egf_with_failed_grade_path)
        client = TestClient(app)
        response = client.get("/api/grades/sub_002")

        assert response.status_code == 200
        data = response.json()
        assert data["submission_id"] == "sub_002"
        assert data["failed"] is True
        assert data["error"]["code"] == "content_policy_violation"
        assert data["error"]["fatal"] is True

    def test_get_grade_not_found(self, minimal_egf_path: Path) -> None:
        app = create_app(minimal_egf_path)
        client = TestClient(app)
        response = client.get("/api/grades/nonexistent")

        assert response.status_code == 404


class TestViewerLLMCallsEndpoint:
    """Tests for /api/llm_calls endpoints."""

    def test_list_llm_calls(self, minimal_egf_path: Path) -> None:
        app = create_app(minimal_egf_path)
        client = TestClient(app)
        response = client.get("/api/llm_calls")

        assert response.status_code == 200
        data = response.json()
        assert len(data["calls"]) == 1
        assert data["calls"][0]["call_id"] == "call_001"
        assert data["calls"][0]["model"] == "test-model"

    def test_get_llm_call_details(self, minimal_egf_path: Path) -> None:
        app = create_app(minimal_egf_path)
        client = TestClient(app)
        response = client.get("/api/llm_calls/call_001")

        assert response.status_code == 200
        data = response.json()
        assert data["call_id"] == "call_001"
        assert data["model"] == "test-model"
        assert data["parameters"]["temperature"] == 0.0
        assert data["parameters"]["max_tokens"] == 100
        assert len(data["input"]["messages"]) == 1
        assert data["output"]["content"] == "test response"
        assert data["output"]["stop_reason"] == "end_turn"
        assert data["usage"]["input_tokens"] == 100
        assert data["usage"]["latency_ms"] == 500

    def test_get_llm_call_not_found(self, minimal_egf_path: Path) -> None:
        app = create_app(minimal_egf_path)
        client = TestClient(app)
        response = client.get("/api/llm_calls/nonexistent")

        assert response.status_code == 404

    def test_get_llm_call_with_top_p(self, egf_with_top_p_path: Path) -> None:
        app = create_app(egf_with_top_p_path)
        client = TestClient(app)
        response = client.get("/api/llm_calls/call_001")

        assert response.status_code == 200
        data = response.json()
        assert data["parameters"]["top_p"] == 0.95


class TestViewerEphemeralMode:
    """Tests for viewer with ephemeral (directory) mode."""

    def test_create_app_with_directory(self, ephemeral_egf_dir: Path) -> None:
        """Viewer can be created with a directory path."""
        app = create_app(ephemeral_egf_dir)
        assert app.title == "EGF Viewer"
        assert app.state.is_directory is True

    def test_create_app_with_file(self, minimal_egf_path: Path) -> None:
        """Viewer sets is_directory=False for file paths."""
        app = create_app(minimal_egf_path)
        assert app.state.is_directory is False

    def test_manifest_endpoint_ephemeral(self, ephemeral_egf_dir: Path) -> None:
        """Manifest endpoint works with ephemeral mode."""
        app = create_app(ephemeral_egf_dir)
        client = TestClient(app)
        response = client.get("/api/manifest")

        assert response.status_code == 200
        data = response.json()
        # Ephemeral EGF has sentinel grading_id
        assert data["grading_id"] == "00000000-0000-0000-0000-000000000000"
        assert data["created_at"] is None
        assert data["content_hash"] is None

    def test_grades_endpoint_ephemeral(self, ephemeral_egf_dir: Path) -> None:
        """Grades endpoint works with ephemeral mode."""
        app = create_app(ephemeral_egf_dir)
        client = TestClient(app)
        response = client.get("/api/grades")

        assert response.status_code == 200
        data = response.json()
        assert len(data["successful"]) == 1
        assert data["successful"][0]["submission_id"] == "sub_001"

    def test_grade_details_endpoint_ephemeral(self, ephemeral_egf_dir: Path) -> None:
        """Grade details endpoint works with ephemeral mode."""
        app = create_app(ephemeral_egf_dir)
        client = TestClient(app)
        response = client.get("/api/grades/sub_001")

        assert response.status_code == 200
        data = response.json()
        assert data["grade"] == 4

    def test_llm_calls_endpoint_ephemeral(self, ephemeral_egf_dir: Path) -> None:
        """LLM calls endpoint works with ephemeral mode."""
        app = create_app(ephemeral_egf_dir)
        client = TestClient(app)
        response = client.get("/api/llm_calls")

        assert response.status_code == 200
        data = response.json()
        assert len(data["calls"]) == 1
        assert data["calls"][0]["call_id"] == "call_001"

    def test_llm_call_details_endpoint_ephemeral(self, ephemeral_egf_dir: Path) -> None:
        """LLM call details endpoint works with ephemeral mode."""
        app = create_app(ephemeral_egf_dir)
        client = TestClient(app)
        response = client.get("/api/llm_calls/call_001")

        assert response.status_code == 200
        data = response.json()
        assert data["model"] == "test-model"

    def test_ephemeral_with_failed_grades(
        self, ephemeral_egf_dir_with_failed: Path
    ) -> None:
        """Ephemeral mode works with failed grades."""
        app = create_app(ephemeral_egf_dir_with_failed)
        client = TestClient(app)
        response = client.get("/api/grades")

        assert response.status_code == 200
        data = response.json()
        assert len(data["successful"]) == 1
        assert len(data["failed"]) == 1
        assert data["failed"][0]["error_code"] == "content_policy_violation"


class TestViewerNoiseAnalysisEndpoint:
    """Tests for /api/noise_analysis endpoint."""

    def test_noise_analysis_basic(self, minimal_egf_path: Path) -> None:
        """Test noise analysis with a single grade."""
        app = create_app(minimal_egf_path)
        client = TestClient(app)
        response = client.get("/api/noise_analysis")

        assert response.status_code == 200
        data = response.json()
        assert data["max_grade"] == 5
        assert data["total_sample_count"] == 1
        assert "per_grade" in data
        assert "total" in data
        assert "sample_counts" in data

        # The mode is at index 4 (probability 0.85)
        # Offsets should be: -4 (0.0), -3 (0.0), -2 (0.0), -1 (0.05), 0 (0.85), +1 (0.1)
        # Only non-zero values are relevant in the aggregation
        assert "4" in data["per_grade"]  # Grade 4 has one sample
        assert data["sample_counts"]["4"] == 1

        # Check total aggregate contains mode offset
        assert "0" in data["total"]

    def test_noise_analysis_recentered_values(self, minimal_egf_path: Path) -> None:
        """Test that distributions are correctly recentered around the mode."""
        app = create_app(minimal_egf_path)
        client = TestClient(app)
        response = client.get("/api/noise_analysis")

        assert response.status_code == 200
        data = response.json()

        # Distribution is [0.0, 0.0, 0.0, 0.05, 0.85, 0.1]
        # Mode is at index 4 (value 0.85)
        # Recentered offsets: {-4: 0.0, -3: 0.0, -2: 0.0, -1: 0.05, 0: 0.85, 1: 0.1}
        total = data["total"]
        assert float(total["0"]) == 0.85  # Mode
        assert float(total["-1"]) == 0.05  # One below mode
        assert float(total["1"]) == 0.1  # One above mode

    def test_noise_analysis_excludes_failed(
        self, egf_with_failed_grade_path: Path
    ) -> None:
        """Test that failed grades are excluded from noise analysis."""
        app = create_app(egf_with_failed_grade_path)
        client = TestClient(app)
        response = client.get("/api/noise_analysis")

        assert response.status_code == 200
        data = response.json()
        # Only 1 successful grade, failed grade should be excluded
        assert data["total_sample_count"] == 1

    def test_noise_analysis_ephemeral_mode(self, ephemeral_egf_dir: Path) -> None:
        """Test noise analysis works with ephemeral mode."""
        app = create_app(ephemeral_egf_dir)
        client = TestClient(app)
        response = client.get("/api/noise_analysis")

        assert response.status_code == 200
        data = response.json()
        assert data["total_sample_count"] == 1
        assert "0" in data["total"]

    def test_noise_analysis_no_successful_grades(
        self, egf_with_all_failed_grades_path: Path
    ) -> None:
        """Test noise analysis when all grades are failed."""
        app = create_app(egf_with_all_failed_grades_path)
        client = TestClient(app)
        response = client.get("/api/noise_analysis")

        assert response.status_code == 200
        data = response.json()
        assert data["total_sample_count"] == 0
        assert data["total"] == {}
        assert data["per_grade"] == {}

    def test_noise_analysis_empty_distribution(
        self, egf_with_empty_distribution_path: Path
    ) -> None:
        """Test noise analysis skips grades with empty distributions."""
        app = create_app(egf_with_empty_distribution_path)
        client = TestClient(app)
        response = client.get("/api/noise_analysis")

        assert response.status_code == 200
        data = response.json()
        # Empty distribution is skipped, so no samples
        assert data["total_sample_count"] == 0
        assert data["total"] == {}