from conftest import PROCESSED

from labour_law.extract import read_processed


def test_committed_file_matches_a_fresh_extraction(articles):
    assert read_processed(PROCESSED) == articles
