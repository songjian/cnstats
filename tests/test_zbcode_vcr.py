import pytest
from cnstats.zbcode import get_tree


@pytest.mark.vcr
def test_get_tree(capsys):
    nodes = get_tree('zb', 'hgyd')
    captured = capsys.readouterr()
    assert isinstance(nodes, list)
    assert len(nodes) > 0
    assert any(n['id'] == 'A01' for n in nodes)
    assert "A01" in captured.out
