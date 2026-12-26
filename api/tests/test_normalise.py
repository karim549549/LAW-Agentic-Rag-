from labour_law.normalise import normalise


def test_spelling_variants_become_equal():
    assert normalise("المادّة (١٣٢) إلى الأجر الأساسى") == "الماده (132) الي الاجر الاساسي"
    assert normalise("الأساسي") == normalise("الأساسى")


def test_line_breaks_become_spaces():
    assert normalise("عقد\nالعمل") == "عقد العمل"
