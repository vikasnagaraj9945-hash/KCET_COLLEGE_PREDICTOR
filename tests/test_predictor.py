from predictor import get_recommendations


def test_recommendations_return_results():
    results = get_recommendations(180, 5000, "General", "Computer Science", "Bengaluru")

    assert results
    assert results[0]["college"]
    assert results[0]["score"] >= 0


def test_all_categories_return_results_when_requested():
    results = get_recommendations(180, 5000, "All", "Computer Science", "Bengaluru")

    assert results
    assert len(results) >= 1
