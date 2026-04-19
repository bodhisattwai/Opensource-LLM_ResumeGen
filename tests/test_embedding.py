import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import numpy as np
from app.services.embedding_service import embed, embed_batch

def test_embed_returns_list():
    result = embed("Software engineer with Python experience")
    assert isinstance(result, list), "embed() must return a list"
    assert all(isinstance(v, float) for v in result), "All values must be floats"
    print(f"  dim={len(result)}, sample={result[:4]}")

def test_embed_dimension():
    result = embed("test")
    assert len(result) == 1024, f"BGE-M3 expected dim=1024, got {len(result)}"

def test_embed_normalized():
    result = embed("Experienced data scientist skilled in ML")
    norm = np.linalg.norm(result)
    assert abs(norm - 1.0) < 1e-5, f"Expected unit norm, got {norm:.6f}"

def test_embed_batch():
    texts = ["Python developer", "Machine learning engineer", "DevOps specialist"]
    results = embed_batch(texts)
    assert len(results) == 3, "embed_batch() must return one vector per input"
    assert len(results[0]) == 1024, "Each vector must have dim=1024"

def test_cosine_similarity_ordering():
    query = "Python backend engineer"
    similar = "Senior Python developer with FastAPI experience"
    different = "Graphic designer with Photoshop skills"

    q = np.array(embed(query))
    s = np.array(embed(similar))
    d = np.array(embed(different))

    sim_similar = float(np.dot(q, s))
    sim_different = float(np.dot(q, d))
    assert sim_similar > sim_different, (
        f"Similar text should score higher: {sim_similar:.4f} vs {sim_different:.4f}"
    )
    print(f"  similar={sim_similar:.4f}, different={sim_different:.4f}")

def test_model_caching():
    from app.services.embedding_service import get_model
    m1 = get_model()
    m2 = get_model()
    assert m1 is m2, "get_model() must return the same cached instance"


TESTS = [
    test_embed_returns_list,
    test_embed_dimension,
    test_embed_normalized,
    test_embed_batch,
    test_cosine_similarity_ordering,
    test_model_caching,
]

if __name__ == "__main__":
    print("Loading BGE-M3 model (first run downloads ~570 MB)...\n")
    passed = 0
    failed = 0
    for test in TESTS:
        name = test.__name__
        try:
            test()
            print(f"  PASS  {name}")
            passed += 1
        except Exception as e:
            print(f"  FAIL  {name}: {e}")
            failed += 1
    print(f"\n{passed} passed, {failed} failed")
    sys.exit(1 if failed else 0)
