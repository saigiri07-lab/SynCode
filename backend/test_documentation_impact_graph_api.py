
import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.db import Base, get_db
from app.main import app
from app.models import User, Project, ProjectVersion
from app.security.authentication import get_current_user


engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


@pytest.fixture
def graph_api_setup():
    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()

    user = User(
        username="graphuser",
        email="graphuser@test.com",
        hashed_password="test",
        is_active=True,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    project = Project(
        name="Graph API Test Project",
        description="Documentation graph API test",
        source_type="zip",
        owner_id=user.id,
    )

    db.add(project)
    db.commit()
    db.refresh(project)

    version = ProjectVersion(
        project_id=project.id,
        version_number=1,
        upload_id="graph-api-test-upload",
        source_type="zip",
        storage_path="test/storage",
    )

    db.add(version)
    db.commit()
    db.refresh(version)

    def override_get_db():
        yield db

    def override_get_current_user():
        return user

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = (
        override_get_current_user
    )

    client = TestClient(app)

    yield {
        "client": client,
        "db": db,
        "user": user,
        "project": project,
        "version": version,
    }

    client.close()
    app.dependency_overrides.clear()

    db.close()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture
def impact_graph():
    return {
        "success": True,
        "nodes": [
            {
                "id": "component:src/pricing.py::calculate_price",
                "type": "function",
                "name": "calculate_price",
                "file_path": "src/pricing.py",
            },
            {
                "id": "documentation:README.md#section-1",
                "type": "documentation_section",
                "name": "Pricing",
                "file_path": "README.md",
            },
        ],
        "edges": [
            {
                "source": "component:src/pricing.py::calculate_price",
                "target": "documentation:README.md#section-1",
                "type": "documented_by",
                "resolution_status": "resolved",
            }
        ],
        "summary": {
            "total_nodes": 2,
            "total_edges": 1,
            "code_components": 1,
            "documentation_sections": 1,
        },
        "validation": {
            "valid": True,
            "errors": [],
            "warnings": [],
        },
        "error": None,
    }


def test_repository_analysis_response_contains_impact_graph(
    graph_api_setup,
    monkeypatch,
    impact_graph,
):
    from app.api import documentation

    client = graph_api_setup["client"]
    version = graph_api_setup["version"]

    monkeypatch.setattr(
        documentation,
        "analyze_repository_documentation",
        lambda *args, **kwargs: {
            "analysis": {
                "code_analysis": {
                    "summary": "Repository analysis completed.",
                    "changed_components": [],
                },
                "documentation_analysis": {
                    "summary": "Documentation analysis completed.",
                    "outdated_documentation": [],
                    "missing_documentation": [],
                },
                "suggested_updates": [],
                "limitations": [],
            },
            "changed_components": [],
            "impact_analysis": {
                "success": True,
                "impacts": [],
                "unmatched_changes": [],
                "affected_files": [],
                "summary": {},
                "error": None,
            },
            "documentation_impact": {
                "success": True,
                "documentation_impacts": [],
                "unmatched_components": [],
                "summary": {},
            },
            "documentation_impact_graph": impact_graph,
        },
    )

    response = client.post(
        f"/documentation/versions/{version.id}/analyze-repository"
    )

    assert response.status_code == 201, response.text

    data = response.json()

    assert "documentation_impact_graph" in data

    returned_graph = data["documentation_impact_graph"]

    assert returned_graph["success"] is True
    assert len(returned_graph["nodes"]) == 2
    assert len(returned_graph["edges"]) == 1

    assert (
        returned_graph["nodes"][0]["id"]
        == "component:src/pricing.py::calculate_price"
    )

    assert (
        returned_graph["edges"][0]["type"]
        == "documented_by"
    )


def test_repository_analysis_response_contains_unmatched_components(
    graph_api_setup,
    monkeypatch,
    impact_graph,
):
    from app.api import documentation

    client = graph_api_setup["client"]
    version = graph_api_setup["version"]

    unmatched_node = {
        "id": "unresolved:src/missing.py::MissingComponent.run",
        "type": "unresolved_component",
        "name": "MissingComponent.run",
        "file_path": "src/missing.py",
        "identifiers": ["MissingComponent.run"],
        "resolution_status": "unresolved",
        "documentation_status": "unmatched",
        "impact_type": "indirect",
        "unmatched_reason": (
            "No exact identifier match was found in the "
            "analysed documentation sections."
        ),
        "changed": False,
        "impact_status": "unresolved",
    }

    graph_with_unmatched = {
        **impact_graph,
        "nodes": [
            *impact_graph["nodes"],
            unmatched_node,
        ],
        "summary": {
            **impact_graph["summary"],
            "total_nodes": 3,
        },
        "validation": {
            "valid": True,
            "errors": [],
            "warnings": [
                "Some impacted components could not be matched "
                "to documentation sections."
            ],
        },
    }

    monkeypatch.setattr(
        documentation,
        "analyze_repository_documentation",
        lambda *args, **kwargs: {
            "analysis": {
                "code_analysis": {
                    "summary": "Repository analysis completed.",
                    "changed_components": [],
                },
                "documentation_analysis": {
                    "summary": "Documentation analysis completed.",
                    "outdated_documentation": [],
                    "missing_documentation": [],
                },
                "suggested_updates": [],
                "limitations": [],
            },
            "changed_components": [],
            "impact_analysis": {
                "success": True,
                "impacts": [],
                "unmatched_changes": [],
                "affected_files": [],
                "summary": {},
                "error": None,
            },
            "documentation_impact": {
                "success": True,
                "documentation_impacts": [],
                "unmatched_components": [
                    {
                        "file_path": "src/missing.py",
                        "identifiers": [
                            "MissingComponent.run"
                        ],
                        "impact_type": "indirect",
                        "code_evidence": {
                            "file_path": "src/missing.py",
                            "identifiers": [
                                "MissingComponent.run"
                            ],
                            "line_number": 5,
                        },
                        "reason": (
                            "No exact identifier match was found "
                            "in the analysed documentation sections."
                        ),
                    }
                ],
                "summary": {
                    "unmatched_documentation_components": 1,
                },
            },
            "documentation_impact_graph": graph_with_unmatched,
        },
    )

    response = client.post(
        f"/documentation/versions/{version.id}/analyze-repository"
    )

    assert response.status_code == 201, response.text

    data = response.json()

    returned_graph = data["documentation_impact_graph"]

    assert returned_graph["success"] is True

    unresolved_nodes = [
        node
        for node in returned_graph["nodes"]
        if node.get("documentation_status") == "unmatched"
    ]

    assert len(unresolved_nodes) == 1

    unresolved_node = unresolved_nodes[0]

    assert unresolved_node["type"] == "unresolved_component"
    assert unresolved_node["resolution_status"] == "unresolved"
    assert unresolved_node["file_path"] == "src/missing.py"
    assert unresolved_node["identifiers"] == [
        "MissingComponent.run"
    ]
    assert unresolved_node["impact_type"] == "indirect"
