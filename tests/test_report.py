from test_reducer.model import ERROR, KILLED, NO_COVERAGE, SURVIVED, Mutant, Report, Summary
from test_reducer.report import render
from test_reducer.report.console import file_gaps, survived_sorted


def _mutant(file, line, status):
    return Mutant(id=f"{file}:{line}", file=file, index=line, line=line, col=0, operator="op",
                  description="", original="a", replacement="b", status=status)


def test_gaps_rank_files_by_undetected_mutants():
    mutants = [
        _mutant("a.py", 1, SURVIVED), _mutant("a.py", 2, KILLED), _mutant("a.py", 3, ERROR),
        _mutant("b.py", 9, SURVIVED), _mutant("b.py", 2, NO_COVERAGE), _mutant("b.py", 5, SURVIVED),
        _mutant("c.py", 1, KILLED),
    ]
    report = Report(root=".", sources=[], tests={}, mutants=mutants, summary=Summary())

    gaps = file_gaps(report)
    assert [(g.file, g.survived, g.no_coverage, g.undetected) for g in gaps] == [("b.py", 2, 1, 3), ("a.py", 1, 0, 1)]
    assert gaps[1].score == 50.0
    assert [m.id for m in survived_sorted(report)] == ["b.py:5", "b.py:9", "a.py:1"]
    md = render(report, "markdown")
    assert "| `b.py` | 3 | 2 | 1 | 0% |" in md
    assert md.index("`b.py:5`") < md.index("`a.py:1`")
